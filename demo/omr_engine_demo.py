#!/usr/bin/env python3
"""
SAGGAZ - Optical Mark Recognition (OMR) & Computer Vision Engine (Showcase Demo)
================================================================================
Amostra sanitizada do pipeline de Visão Computacional usado no SAGGAZ para leitura
e correção automatizada de cartões-resposta físicos.

Estágios do Pipeline:
0. Validação defensiva de cabeçalho (<= 50 MP) contra bombas de descompressão,
   antes de decodificar os pixels na memória do worker.
1. Leitura de imagem & pré-processamento (escala de cinza e redução de ruído).
2. Decodificação de QR Code com tolerância a rotações (0°, 90°, 180°, 270°).
3. Detecção dos 4 marcadores fiduciais via binarização de Otsu e contornos.
4. Transformação de perspectiva (homografia) para geometria A4 (1654 x 2339 px).
5. Retorno estruturado em JSON pronto para amostragem de densidade das bolhas OMR.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import tempfile
import zlib
from pathlib import Path
from typing import Any

MAX_PIXELS_FOTO = 50_000_000  # 50 MP (trava de produção contra bomba de descompressão)


def ler_dimensoes_cabecalho(caminho_imagem: Path) -> tuple[int, int] | None:
    """Lê largura e altura diretamente do cabeçalho (PNG/JPEG/WebP) sem decodificar pixels."""
    if not caminho_imagem.is_file():
        return None

    with caminho_imagem.open("rb") as f:
        cabecalho = f.read(32)

        # PNG: assinatura de 8 bytes + chunk IHDR (largura/altura em bytes 16..24)
        if len(cabecalho) >= 24 and cabecalho[:8] == b"\x89PNG\r\n\x1a\n" and cabecalho[12:16] == b"IHDR":
            largura, altura = struct.unpack(">II", cabecalho[16:24])
            return largura, altura

        # WebP (VP8X / VP8 / VP8L)
        if len(cabecalho) >= 30 and cabecalho[:4] == b"RIFF" and cabecalho[8:12] == b"WEBP":
            chunk = cabecalho[12:16]
            if chunk == b"VP8X":
                largura = 1 + int.from_bytes(cabecalho[24:27], "little")
                altura = 1 + int.from_bytes(cabecalho[27:30], "little")
                return largura, altura
            if chunk == b"VP8 " and cabecalho[23:26] == b"\x9d\x01\x2a":
                largura, altura = struct.unpack("<HH", cabecalho[26:30])
                return largura & 0x3FFF, altura & 0x3FFF
            if chunk == b"VP8L":
                bits = struct.unpack("<I", cabecalho[21:25])[0]
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1

        # JPEG: percorre marcadores SOF para ler dimensões sem descompactar
        if len(cabecalho) >= 2 and cabecalho[:2] == b"\xff\xd8":
            f.seek(2)
            while True:
                marcador_inicio = f.read(1)
                if not marcador_inicio:
                    break
                if marcador_inicio != b"\xff":
                    continue
                marcador = f.read(1)
                while marcador == b"\xff":
                    marcador = f.read(1)
                if not marcador:
                    break
                codigo = marcador[0]
                if codigo in (0xD8, 0xD9, 0x01) or (0xD0 <= codigo <= 0xD7):
                    continue
                tam_bytes = f.read(2)
                if len(tam_bytes) < 2:
                    break
                tamanho = struct.unpack(">H", tam_bytes)[0]
                if codigo in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    sof = f.read(5)
                    if len(sof) < 5:
                        break
                    altura, largura = struct.unpack(">HH", sof[1:5])
                    return largura, altura
                f.seek(tamanho - 2, 1)

    return None


def validar_limites_imagem(caminho_imagem: Path, max_pixels: int = MAX_PIXELS_FOTO) -> dict[str, Any]:
    """Recusa arquivos com cabeçalho inválido ou resolução acima do limite antes do OpenCV."""
    dimensoes = ler_dimensoes_cabecalho(caminho_imagem)
    if dimensoes is None:
        return {
            "valido": False,
            "erro": "Cabeçalho de imagem ilegível ou formato não suportado (use PNG, JPEG ou WebP).",
        }

    largura, altura = dimensoes
    total_pixels = largura * altura
    megapixels = round(total_pixels / 1_000_000, 2)

    if largura <= 0 or altura <= 0:
        return {
            "valido": False,
            "erro": "Dimensões de imagem inválidas no cabeçalho.",
        }

    if total_pixels > max_pixels:
        return {
            "valido": False,
            "largura": largura,
            "altura": altura,
            "megapixels": megapixels,
            "limite_megapixels": round(max_pixels / 1_000_000, 2),
            "erro": (
                f"Imagem rejeitada antes da decodificação: {largura}x{altura} ({megapixels} MP) "
                f"excede o limite de segurança de {round(max_pixels / 1_000_000, 2)} MP."
            ),
        }

    return {
        "valido": True,
        "largura": largura,
        "altura": altura,
        "megapixels": megapixels,
    }


def _criar_png_cabecalho_minimo(caminho: Path, largura: int, altura: int) -> None:
    """Gera um PNG válido com dimensões arbitrárias para testar a trava contra bomba de descompressão."""
    def chunk(tipo: bytes, dados: bytes) -> bytes:
        crc = zlib.crc32(tipo + dados) & 0xFFFFFFFF
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", largura, altura, 8, 0, 0, 0, 0)
    # Não precisa ser decodificado no teste de cabeçalho; mantém arquivo em < 100 bytes
    conteudo = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IEND", b"")
    caminho.write_bytes(conteudo)


def _importar_opencv() -> tuple[Any, Any] | None:
    """Importa OpenCV e NumPy sob demanda, permitindo --help e --demo sem dependências pesadas."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return None
    return cv2, np


class OMRVisionEngine:
    """Motor de visão computacional responsável pelo alinhamento e leitura óptica."""

    def __init__(self, debug_mode: bool = False, max_pixels: int = MAX_PIXELS_FOTO) -> None:
        self.debug_mode = debug_mode
        self.max_pixels = max_pixels
        deps = _importar_opencv()
        if deps is None:
            raise RuntimeError(
                "Bibliotecas 'opencv-python' e 'numpy' são necessárias para o pipeline completo de imagem."
            )
        self.cv2, self.np = deps
        self.qr_detector = self.cv2.QRCodeDetector()

    def decodificar_qr_robusto(self, imagem_bgr: Any) -> tuple[str | None, Any, int]:
        """Tenta decodificar o QR Code em múltiplos ângulos de orientação."""
        cv2 = self.cv2
        rotacoes = [
            (0, None),
            (90, cv2.ROTATE_90_CLOCKWISE),
            (180, cv2.ROTATE_180),
            (270, cv2.ROTATE_90_COUNTERCLOCKWISE),
        ]

        for angulo, codigo in rotacoes:
            img = imagem_bgr if codigo is None else cv2.rotate(imagem_bgr, codigo)
            h, w = img.shape[:2]
            escalas = [1.0]
            if max(h, w) > 2000:
                escalas.append(1500.0 / max(h, w))

            for escala in escalas:
                redim = img if escala == 1.0 else cv2.resize(img, (int(w * escala), int(h * escala)))
                conteudo, _, _ = self.qr_detector.detectAndDecode(redim)
                if conteudo and len(conteudo.strip()) > 0:
                    return conteudo.strip(), img, angulo

        return None, imagem_bgr, 0

    def detectar_cantos_fiduciais(self, imagem_bgr: Any) -> Any | None:
        """Localiza os 4 marcadores quadrados fiduciais e retorna os vértices ordenados."""
        cv2, np = self.cv2, self.np
        gray = cv2.cvtColor(imagem_bgr, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

        contornos, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        area_total = h * w
        candidatos: list[tuple[float, float]] = []

        for c in contornos:
            area = cv2.contourArea(c)
            # Marcador fiducial calibrado para ocupar entre 0.05% e 1.5% da folha A4
            if not (0.0005 * area_total <= area <= 0.015 * area_total):
                continue
            peri = cv2.arcLength(c, True)
            aprox = cv2.approxPolyDP(c, 0.04 * peri, True)
            if len(aprox) == 4 and cv2.isContourConvex(aprox):
                _, _, cw, ch = cv2.boundingRect(aprox)
                aspect_ratio = float(cw) / ch
                if 0.75 <= aspect_ratio <= 1.25:
                    m = cv2.moments(aprox)
                    if m["m00"] > 0:
                        candidatos.append((m["m10"] / m["m00"], m["m01"] / m["m00"]))

        if len(candidatos) < 4:
            return None

        # Ordenar os 4 cantos mais extremos: [Top-Left, Top-Right, Bottom-Right, Bottom-Left]
        candidatos = sorted(candidatos, key=lambda p: p[0] + p[1])
        top_left = candidatos[0]
        bottom_right = candidatos[-1]

        restantes = sorted(candidatos[1:-1], key=lambda p: p[0] - p[1])
        bottom_left = restantes[0]
        top_right = restantes[-1]

        return np.array([top_left, top_right, bottom_right, bottom_left], dtype=np.float32)

    def corrigir_perspectiva(
        self,
        imagem_bgr: Any,
        cantos: Any,
        largura: int = 1654,
        altura: int = 2339,
    ) -> Any:
        """Aplica warpPerspective para desinclinar e normalizar a geometria da página A4."""
        cv2, np = self.cv2, self.np
        destino = np.array(
            [
                [0, 0],
                [largura - 1, 0],
                [largura - 1, altura - 1],
                [0, altura - 1],
            ],
            dtype=np.float32,
        )

        matriz = cv2.getPerspectiveTransform(cantos, destino)
        return cv2.warpPerspective(imagem_bgr, matriz, (largura, altura))

    def processar_folha(self, caminho_imagem: str) -> dict[str, Any]:
        """Executa o pipeline completo sobre uma imagem de entrada."""
        caminho = Path(caminho_imagem)

        # 0. Trava de segurança antes de carregar a imagem na RAM (bomba de descompressão)
        validacao = validar_limites_imagem(caminho, max_pixels=self.max_pixels)
        if not validacao["valido"]:
            return {"sucesso": False, **validacao}

        imagem = self.cv2.imread(str(caminho))
        if imagem is None:
            return {"sucesso": False, "erro": f"Não foi possível decodificar a imagem: {caminho_imagem}"}

        # 1. Decodificar QR Code com compensação de ângulo
        token, img_orientada, angulo = self.decodificar_qr_robusto(imagem)
        if not token:
            return {
                "sucesso": False,
                "erro": "QR Code identificador da avaliação não foi detectado com precisão suficiente.",
            }

        # 2. Localizar marcadores fiduciais
        cantos = self.detectar_cantos_fiduciais(img_orientada)
        if cantos is None:
            return {
                "sucesso": False,
                "erro": "Marcadores fiduciais de canto não encontrados para calibragem geométrica.",
            }

        # 3. Retificação de perspectiva
        folha_alinhada = self.corrigir_perspectiva(img_orientada, cantos)

        return {
            "sucesso": True,
            "token_avaliacao": token,
            "angulo_compensado": angulo,
            "entrada_validada": {
                "largura_px": validacao["largura"],
                "altura_px": validacao["altura"],
                "megapixels": validacao["megapixels"],
            },
            "geometria_normalizada": {
                "largura_px": folha_alinhada.shape[1],
                "altura_px": folha_alinhada.shape[0],
            },
            "status": "Folha alinhada e pronta para amostragem de densidade das bolhas OMR",
        }


def executar_demo_sintetica(max_pixels: int = MAX_PIXELS_FOTO) -> dict[str, Any]:
    """Executa demonstração autocontida (sem foto externa) das proteções e do alinhamento."""
    with tempfile.TemporaryDirectory(prefix="saggaz_omr_demo_") as tmp:
        pasta = Path(tmp)
        folha_valida = pasta / "folha_a4_valida.png"
        bomba_png = pasta / "bomba_descompressao.png"

        _criar_png_cabecalho_minimo(folha_valida, 1654, 2339)
        _criar_png_cabecalho_minimo(bomba_png, 10000, 10000)

        resultado: dict[str, Any] = {
            "demo": "SAGGAZ OMR Security & Vision Demo",
            "validacao_cabecalho": {
                "folha_a4_150dpi": validar_limites_imagem(folha_valida, max_pixels=max_pixels),
                "bomba_descompressao_100mp": {
                    "tamanho_arquivo_bytes": bomba_png.stat().st_size,
                    **validar_limites_imagem(bomba_png, max_pixels=max_pixels),
                },
            },
        }

        deps = _importar_opencv()
        if deps is None:
            resultado["alinhamento_opencv"] = {
                "opencv_disponivel": False,
                "observacao": (
                    "Instale 'opencv-python' e 'numpy' para executar também a detecção de "
                    "fiduciais e a retificação de perspectiva (warpPerspective)."
                ),
            }
            return resultado

        cv2, np = deps
        motor = OMRVisionEngine(debug_mode=True, max_pixels=max_pixels)

        # Cria folha sintética 800x1100 com 4 marcadores fiduciais quadrados nos cantos
        folha = np.full((1100, 800, 3), 255, dtype=np.uint8)
        for x, y in ((40, 40), (710, 40), (710, 1010), (40, 1010)):
            cv2.rectangle(folha, (x, y), (x + 50, y + 50), (0, 0, 0), -1)

        cantos = motor.detectar_cantos_fiduciais(folha)
        alinhada = motor.corrigir_perspectiva(folha, cantos) if cantos is not None else None
        resultado["alinhamento_opencv"] = {
            "opencv_disponivel": True,
            "fiduciais_detectados": int(len(cantos)) if cantos is not None else 0,
            "geometria_normalizada": (
                {"largura_px": int(alinhada.shape[1]), "altura_px": int(alinhada.shape[0])}
                if alinhada is not None
                else None
            ),
        }
        return resultado


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="SAGGAZ OMR Vision Engine — demonstração sanitizada do pipeline de leitura óptica.",
    )
    parser.add_argument(
        "imagem",
        nargs="?",
        help="Caminho para uma foto/scan de cartão-resposta (PNG, JPEG ou WebP).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Executa demonstração sintética (validação contra bomba de descompressão + fiduciais OpenCV).",
    )
    parser.add_argument(
        "--max-mp",
        type=float,
        default=50.0,
        help="Limite máximo de megapixels aceito no cabeçalho da imagem (padrão: 50.0).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    args = parser.parse_args(argv)
    max_pixels = int(args.max_mp * 1_000_000)

    if args.demo:
        print(json.dumps(executar_demo_sintetica(max_pixels=max_pixels), indent=2, ensure_ascii=False))
        return 0

    if not args.imagem:
        parser.print_help()
        return 0

    try:
        motor = OMRVisionEngine(debug_mode=True, max_pixels=max_pixels)
    except RuntimeError as exc:
        print(json.dumps({"sucesso": False, "erro": str(exc)}, indent=2, ensure_ascii=False))
        return 1

    resultado = motor.processar_folha(args.imagem)
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
    return 0 if resultado.get("sucesso") else 1


if __name__ == "__main__":
    sys.exit(main())
