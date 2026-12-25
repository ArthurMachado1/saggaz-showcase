# 🎓 SAGGAZ — Automated Assessment & Computer Vision Grading Platform

<p align="center">
  <img src="https://img.shields.io/badge/Laravel-13.x-FF2D20?style=for-the-badge&logo=laravel&logoColor=white" alt="Laravel 13" />
  <img src="https://img.shields.io/badge/PHP-8.4_Nginx_FPM-777BB4?style=for-the-badge&logo=php&logoColor=white" alt="PHP 8.4 + Nginx/PHP-FPM" />
  <img src="https://img.shields.io/badge/Python-OpenCV_ReportLab-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python OpenCV ReportLab" />
  <img src="https://img.shields.io/badge/React_Native-Expo_SDK_57-000020?style=for-the-badge&logo=expo&logoColor=white" alt="Expo SDK 57" />
  <img src="https://img.shields.io/badge/PostgreSQL-16%2F17_RLS-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL + RLS" />
  <img src="https://img.shields.io/badge/Playwright-E2E_Tested-2EAD33?style=for-the-badge&logo=playwright&logoColor=white" alt="Playwright E2E" />
  <img src="https://img.shields.io/badge/AWS_EC2-Cloudflare_Zero_Trust-FF9900?style=for-the-badge&logo=amazon-aws&logoColor=white" alt="AWS EC2 + Cloudflare" />
</p>

<h3 align="center">A prova sai do papel. A nota chega no celular.</h3>

<p align="center">
  <a href="https://saggaz.app"><strong>🌐 Acessar o SAGGAZ em Produção</strong></a> &nbsp;·&nbsp;
  <a href="#-3-engenharia-em-produção-performance-segurança--resiliência"><strong>⚡ Benchmarks & Hardening</strong></a> &nbsp;·&nbsp;
  <a href="#-4-pirâmide-de-qualidade--testes-automatizados"><strong>🧪 Suíte de Testes</strong></a> &nbsp;·&nbsp;
  <a href="#-6-documentação-da-api-restful"><strong>📡 API REST</strong></a>
</p>

> **Sobre este repositório:** os repositórios principais do SAGGAZ (`Saggaz`, `TelaAlunoSaggaz` e `saggaz-notification-service`) são privados. Este repositório é a **vitrine pública de engenharia e portfólio**, documentando a arquitetura real de produção, decisões de design, métricas de performance, endurecimento de segurança e uma demonstração executável do motor OMR.

<p align="center">
  <img src="docs/assets/dashboard.png" alt="Dashboard do professor no SAGGAZ mostrando média geral, evolução das notas por avaliação, filtros por turma e indicadores de pendência" width="960" />
</p>

---

## 📌 1. Visão Geral & Produto em Ação

A correção de avaliações escolares e simulados em larga escala enfrenta três gargalos críticos:
1. **Sobrecarga docente:** professores gastam horas corrigindo centenas de cartões-resposta manualmente, atrasando o retorno pedagógico.
2. **Fragilidade operacional e cola:** provas idênticas facilitam cópia entre alunos e a digitação manual de notas gera erros.
3. **Baixa visibilidade analítica:** sem consolidação imediata, lacunas de aprendizagem só aparecem no fim do bimestre.

### 💡 A Solução SAGGAZ
Concebido no Laboratório de Projeto Aplicado (**CEFET-MG — Campus Varginha**) e hoje mantido em **evolução contínua como produto ativo** em [saggaz.app](https://saggaz.app), o SAGGAZ automatiza todo o ciclo avaliativo:

<table>
<tr>
<td width="50%" valign="middle">

#### 📚 Banco Oficial do ENEM & Escolas do INEP
Mais de **2.600 questões oficiais do ENEM (2009–2023)** com mídia em AWS S3, busca por enunciado, filtros por área e ano, criação de questões autorais e **reordenação por arraste** com pré-visualização. Cadastro de turmas integrado ao **catálogo de escolas do INEP** em cascata (`Estado → Cidade → Escola`).

</td>
<td width="50%">
  <img src="docs/assets/banco-de-questoes.png" alt="Criação de avaliação com banco de questões do ENEM e reordenação por arraste" width="100%" />
</td>
</tr>
<tr>
<td width="50%" valign="middle">

#### 📄 Provas Embaralhadas em PDF com QR Code
Geração automatizada em Python (**ReportLab**) de uma versão exclusiva por aluno — embaralhando questões e alternativas de forma idempotente, evitando corte de questões entre páginas e imprimindo cabeçalho personalizado, **QR Code único** e cartão-resposta.

</td>
<td width="50%">
  <img src="docs/assets/pdf.png" alt="Cabeçalho de prova em PDF com nome do aluno, versão, QR Code e cartão-resposta" width="100%" />
</td>
</tr>
<tr>
<td width="50%" valign="middle">

#### 📱 App Mobile do Aluno (Expo SDK 57)
Aplicativo em **React Native + Expo SDK 57** (`v2.6.0`) com login via **Supabase Auth**, confirmação de e-mail por código de 6 dígitos, câmera para leitura do QR Code/cartão-resposta, evolução de notas, reentrada em turma por código, troca de senha e exclusão definitiva de conta.

</td>
<td width="50%">
  <img src="docs/assets/app-do-aluno.png" alt="App do aluno com atalho para leitura de QR Code e gráfico de evolução das notas" width="100%" />
</td>
</tr>
<tr>
<td width="50%" valign="middle">

#### ✅ Revisão Assistida de OMR & Push Notifications
O motor de Visão Computacional corrige a folha automaticamente e **sinaliza dupla marcação ou bolha dúbia** para revisão manual do professor. Quando o professor aciona **Liberar resultados**, o microsserviço de notificações dispara push para a turma inteira.

</td>
<td width="50%">
  <img src="docs/assets/notas.png" alt="Tela de notas por aluno com alerta de revisão óptica e botão de liberar resultados" width="100%" />
</td>
</tr>
</table>

---

## 🏛️ 2. Arquitetura de Produção

A plataforma combina um **monólito modular de alto desempenho** em Laravel 13 (servido por **Nginx + PHP-FPM**) com workers isolados de Visão Computacional/PDF em Python e um microsserviço assíncrono de push em Node.js/Fastify, operando sobre PostgreSQL com **19 entidades tipadas em português, UUIDv4 e Row Level Security (RLS)**.

### 📐 Diagrama Arquitetural Atual

```mermaid
flowchart TD
    subgraph Clientes ["📱 Clientes & Superfícies"]
        App["App Mobile do Aluno\n(React Native / Expo SDK 57)"]
        WebAdmin["Painel Administrativo\n(Filament v5 / Livewire v4)"]
        WebTeacher["Área do Professor & Landing\n(Blade / Livewire v4)"]
    end

    subgraph Borda ["🛡️ Borda, Identidade & E-mail"]
        CF["Cloudflare Zero Trust Tunnel\n(WAF + HTTPS + Turnstile)"]
        SupaAuth["Supabase Auth\n(JWT / JWKS ES256 + OTP 6 dígitos)"]
        Resend["Resend SMTP / API\n(SPF + DKIM + DMARC 10/10)"]
    end

    subgraph EC2 ["⚡ AWS EC2 — Docker Compose"]
        subgraph AppContainer ["Container app (Nginx + PHP-FPM + Supervisor)"]
            Nginx["Nginx + PHP-FPM\n(5 workers static + OPcache)"]
            Laravel["Core Laravel 13 / PHP 8.4\n(Regras de Negócio & API REST)"]
            Nginx --> Laravel
        end

        subgraph PythonWorkers ["👁️ Workers Python (Process CLI Isolado)"]
            LeitorOMR["OMR Engine\n(OpenCV / NumPy / QR Decoder)"]
            GeradorPDF["Gerador de Provas PDF\n(ReportLab / Embaralhamento)"]
        end

        PushService["saggaz-notification-service\n(Node.js / Fastify / TypeScript)"]

        Laravel -->|"Execução isolada"| LeitorOMR
        Laravel -->|"Execução isolada"| GeradorPDF
        Laravel -->|"POST /eventos (X-SAGGAZ-SECRET)"| PushService
    end

    subgraph Dados ["💾 Persistência, Mídia & Entrega"]
        PG[("PostgreSQL 16/17 — Supabase\n(19 Tabelas / UUIDv4 / RLS)")]
        S3["AWS S3\n(Mídias de Questões do ENEM)"]
        ExpoPush["Expo Push API / FCM"]
    end

    App --> CF
    WebAdmin --> CF
    WebTeacher --> CF
    CF --> Nginx
    App --> SupaAuth
    Laravel --> SupaAuth
    Laravel --> Resend
    Laravel --> PG
    Laravel --> S3
    PushService --> PG
    PushService --> ExpoPush
    ExpoPush -->|"Push Notifications"| App
```

### 🧠 Decisões Arquiteturais (ADRs)
* **Monólito Modular sobre Microsserviços (ADR 2026-06):** A arquitetura inicial com microsserviços e RabbitMQ foi consolidada em um monólito Laravel 13, eliminando latência de rede e complexidade operacional sem perder isolamento dos workers Python e do serviço de push.
* **Herança por PK Compartilhada (ADR 2026-07):** `admin`, `professor` e `aluno` compartilham a chave primária `usuario_id` (UUIDv4) com `usuario`, eliminando ambiguidades de identidade.
* **Remoção Preservando Histórico:** Desvincular um aluno da turma torna `aluno.turma_id` nulo sem apagar avaliações anteriores; o aluno pode reentrar em uma nova turma via código pelo app.
* **Zero Portas Expostas na EC2:** Todo o tráfego público entra exclusivamente pelo **Cloudflare Tunnel**, com `trustProxies` restrito para impedir forjamento de host/porta.

---

## ⚡ 3. Engenharia em Produção: Performance, Segurança & Resiliência

Entre novembro e dezembro de 2026, o SAGGAZ passou por uma rodada intensa de endurecimento baseada em **tráfego e incidentes reais de produção**.

### 🚀 Migração de Runtime: `artisan serve` → Nginx + PHP-FPM
O contêiner `app` deixou de usar o servidor single-thread `php artisan serve` e passou a rodar **Nginx + PHP-FPM** (`5` workers `pm=static`, OPcache habilitado e gerenciado por Supervisor), com limpeza automática de views Blade compiladas no `entrypoint.sh` a cada deploy:

| Cenário Medido | `artisan serve` | Nginx + PHP-FPM | Ganho |
| :--- | :---: | :---: | :---: |
| **10 requisições simultâneas (p50)** | `295 ms` | **`41 ms`** | **~7,2× mais rápido** |
| **Login durante geração de PDF** | `13,5 s` | **`50 ms`** | **~270× mais rápido** |

### 🛡️ Hardening & Defesa contra Abuso Real
* **Mitigação de Bot/Spam (~3.500 POSTs/dia):** Após detectar um bot disparando requisições contra o cadastro para abusar do domínio de e-mail, foram implementadas camadas combinadas:
  - **Cloudflare Turnstile** no cadastro e na recuperação de senha com validação server-side estrita de `action` e `hostname` (fail-closed quando indisponível).
  - **Rate limiters dedicados por ação e recurso:** `professor-login` (por conta + teto por IP, com página `429` amigável), `professor-envio-codigo`, `professor-codigo`, `omr` (`6 req/min` por usuário), `pdf` (`10 req/min` por usuário) e `app-aluno`.
  - **Regra `NomePessoa` e sanitização de e-mail:** bloqueia URLs, HTML e dígitos no cadastro/perfil e fixa a saudação do e-mail de verificação.
  - **Proteção contra envio duplo e interrompido:** deduplicação server-side (`EnvioUnico`) e recuperação de botão no front-end caso o envio seja abortado no meio.
* **Proteção contra Bomba de Descompressão no OMR:** Antes de invocar o OpenCV, o backend valida o cabeçalho da imagem (`getimagesize`) e rejeita arquivos ilegíveis ou acima de **50 MP** com `422` — impedindo que um PNG de poucos KB estoure os ~900 MB de RAM da instância EC2.
* **Verificação de E-mail & RLS:** Fluxo próprio de cadastro e "Esqueci minha senha" via tabela `codigo_verificacao` (código de 6 dígitos com hash, validade de 15 min, validação e consumo atômicos, **RLS habilitado e auditado via `verificar_policies.py`**) e envio via **Resend** (`mail.saggaz.app`, nota **10/10** no Mail-Tester com SPF, DKIM e DMARC).
* **Blindagem de Painel, Proxy e Seeder:**
  - `trustProxies` descarta `X-Forwarded-Host`, `X-Forwarded-Prefix` e `X-Forwarded-Port` para impedir envenenamento de URLs geradas.
  - Remoção de `DeleteBulkAction` em recursos críticos do Filament (evitando exclusão em cascata acidental de matrículas e notas) e policies somente-leitura (`Auditoria`, `Correcao`, `Metrica`).
  - `DemoSeeder` bloqueado para executar apenas em banco local (`db`/`localhost`/`127.0.0.1`), incluindo inspeção de `DB_URL`.

### 🔄 CI/CD Observável com Rollback
* **CI (GitHub Actions):** Publicação de imagem no **GHCR** condicionada a PR aprovado e suíte de testes verde.
* **CD na EC2 (`deploy-auto.sh`):** Atualização automatizada com healthcheck, rollback em caso de falha e **alertas por e-mail via API do Resend** (deploy concluído, rollback ou trava por migration), mantendo diagnósticos restritos a arquivos `600` no host sem vazar logs sensíveis.

---

## 🧪 4. Pirâmide de Qualidade & Testes Automatizados

O ecossistema mantém cobertura automatizada em múltiplas camadas:

| Camada | Ferramenta | Escopo Coberto |
| :--- | :--- | :--- |
| **Backend Feature & Unit** | PHPUnit 12 | **49 arquivos de teste** (`tests/Feature` + `tests/Unit`): regras de negócio, OMR, bomba de 50 MP, Turnstile, rate limiters, host/porta forjados, `DeleteBulkAction`, envio duplo, recuperação/verificação por e-mail, RLS e API mobile. |
| **E2E Web (Desktop & Mobile)** | **Playwright** | **6 specs** (`cadastro`, `login`, `turma`, `prova`, `nota`, `envio-interrompido`) em Chromium **`1280 px`** e **`390 px` com toque**, rodando contra a **imagem Docker de produção** + PostgreSQL em memória + **Mailpit** descartável. |
| **Visão Computacional & PDF** | `pytest` | **6 arquivos de teste** validando leitura OMR, geração do cartão-resposta, formatação de enunciados ENEM/autorais e paginação sem corte. |
| **Regressão de Container** | Shell (`tests/docker/views-antigas.sh`) | Garante limpeza de views Blade compiladas em cache ao subir nova imagem Docker. |
| **App Mobile (`TelaAlunoSaggaz`)** | Jest + `jest-expo` | **9 suítes de teste** cobrindo autenticação Supabase, confirmação por código de 6 dígitos, parser de QR Code, envio de respostas, ajustes e gerenciamento de conta. |

---

## 🔬 5. Pipeline de Visão Computacional (OMR & Leitura Óptica)

O motor em Python/OpenCV (`scripts/omr/leitor_omr.py`) opera em 6 estágios para lidar com fotos tiradas em smartphones sob inclinação e iluminação variada:

```mermaid
flowchart LR
    Foto["📷 Foto da Folha\n(Mobile / Scanner)"] --> Guard["🛡️ Checagem de Cabeçalho\n(<= 50 MP / Anti-Bomb)"]
    Guard --> QR["🔍 Decodificação QR\n(0°, 90°, 180°, 270°)"]
    QR --> Otsu["🔲 Binarização de Otsu\n& Filtro de Contornos"]
    Otsu --> Fiducial["📐 4 Marcadores Fiduciais\n(AR 0.75–1.25)"]
    Fiducial --> Warp["🔄 Retificação de Perspectiva\n(1654 × 2339 px — A4)"]
    Warp --> Bubble["📊 Densidade das Bolhas\n(Sinaliza Dupla Marcação)"]
    Bubble --> JSON["📝 Payload JSON\n(Gabarito + Revisões)"]
```

1. **Validação Pré-Decodificação:** Confere o cabeçalho do arquivo antes de abrir os pixels na memória, bloqueando imagens corrompidas ou acima de 50 MP.
2. **QR Code Multi-Ângulo:** Tenta decodificar o token da `versao_prova` em 0°, 90°, 180° e 270°, com downscaling adaptativo acima de 2000 px.
3. **Marcadores Fiduciais:** Binarização de Otsu + filtragem geométrica (4 vértices convexos, razão de aspecto entre `0,75` e `1,25`, área proporcional à folha A4).
4. **Transformação de Perspectiva:** Matriz de homografia (`cv2.warpPerspective`) projetando o cartão em `1654 × 2339 px` (A4 a 150 DPI).
5. **Extração OMR & Sinalização:** Mede a densidade de preenchimento por bolha e marca questões com dupla marcação ou leitura incerta para revisão humana no painel do professor.

---

## 📡 6. Documentação da API RESTful

Todas as rotas do app mobile exigem JWT válido do Supabase Auth (`auth.supabase`) e passam por rate limiting (`throttle:app-aluno`):

```http
Authorization: Bearer <supabase_access_token>
Content-Type: application/json
```

### Resumo de Endpoints

| Método & Rota | Proteção Extra | Descrição |
| :--- | :--- | :--- |
| `POST /api/correcao/omr` | `throttle:omr` (6/min) | Leitura óptica direta pela foto (QR extraído da imagem) |
| `POST /api/correcao/{token}/omr` | `throttle:omr` (6/min) | Leitura óptica vinculada a um token previamente lido |
| `GET /api/correcao/{token}` | `auth.supabase` | Retorna questões (se pendente) ou espelho/status da prova |
| `POST /api/correcao/{token}` | `auth.supabase` | Submissão manual de respostas pelo app (`409` se já respondida) |
| `GET /api/aluno/provas` | `auth.supabase` | Histórico consolidado de avaliações do aluno |
| `POST /api/aluno/turma` | `auth.supabase` | Entrada/reentrada em turma via código (`409` se já vinculado) |
| `DELETE /api/aluno/conta` | `auth.supabase` | Exclusão definitiva da conta, dispositivos push e `auth.users` |
| `POST /eventos` *(interno)* | `X-SAGGAZ-SECRET` | Disparo de push notifications via `saggaz-notification-service` |

---

### `POST /api/correcao/omr` e `POST /api/correcao/{token}/omr`
Realiza a leitura óptica e correção da folha via upload multipart (`foto`, máx. 15 MB) ou JSON (`foto_base64`, máx. 20 MB), com rejeição automática acima de **50 MP**.

#### Resposta (`200 OK` — Notas Liberadas)
```json
{
  "sucesso": true,
  "status": "respondida",
  "avaliacao": {
    "titulo": "Simulado 1º Bimestre - Ciências da Natureza",
    "token": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "total_questoes": 10,
    "acertos": 8,
    "nota": 8.0,
    "respostas": [
      { "numero": 1, "marcada": "A", "correta": "A", "acertou": true },
      { "numero": 2, "marcada": "C", "correta": "B", "acertou": false }
    ]
  }
}
```

#### Resposta (`200 OK` — Aguardando Liberação do Professor)
```json
{
  "sucesso": true,
  "status": "aguardando_liberacao",
  "mensagem": "Sua folha de respostas foi processada com sucesso. As notas serão exibidas assim que o professor liberar o gabarito oficial.",
  "protocolo": "98f4e12c-4e56-4211-b84a-9e120bc73a11"
}
```

#### Códigos de Erro Comuns
| HTTP | Cenário |
| :---: | :--- |
| `403` | Versão da prova pertence a outro aluno (`versao_prova.aluno_id != aluno.usuario_id`). |
| `409` | Avaliação já respondida ou aluno já vinculado a uma turma (`POST /api/aluno/turma`). |
| `422` | Imagem > 50 MP, cabeçalho ilegível, QR/marcadores não detectados ou código de turma inválido. |
| `429` | Limite de taxa excedido (`omr`: 6/min por usuário). |

---

### `POST /api/aluno/turma`
Permite que um aluno sem turma (por exemplo, após ter sido removido de uma turma anterior preservando seu histórico) entre em uma nova turma pelo código de matrícula.

**Payload:**
```json
{
  "codigo": "3ANO-A-2026"
}
```

**Resposta (`200 OK`):**
```json
{
  "message": "Você entrou na turma 3º Ano A - Ensino Médio.",
  "turma": {
    "id": "turma-uuid-001",
    "nome": "3º Ano A - Ensino Médio",
    "matricula": "3ANO-A-2026"
  }
}
```

---

### `DELETE /api/aluno/conta`
Exclui definitivamente a conta do aluno (em transação atômica), removendo dispositivos de notificação (`notificacao.dispositivo`), registros de `usuario`/`aluno` em cascata e a conta em `auth.users`. Bloqueia com `409` se o usuário também possuir perfil de professor ou administrador.

---

### `POST /eventos` (Microsserviço Interno de Push)
Consumido internamente pelo Laravel na rede Docker (`http://notificacoes:3001/eventos`) ao liberar resultados:

```http
POST http://notificacoes:3001/eventos
X-SAGGAZ-SECRET: <INTERNAL_API_SECRET>
Content-Type: application/json
```

```json
{
  "evento": "RESULTADOS_LIBERADOS",
  "turma_id": "turma-uuid-001",
  "prova_id": "prova-uuid-002",
  "titulo": "Resultados Liberados",
  "corpo": "As notas da prova de Biologia já estão disponíveis no aplicativo.",
  "dados": {
    "tela": "detalhes_prova",
    "prova_id": "prova-uuid-002"
  }
}
```

---

## 🚀 7. Como Executar a Demonstração Local (Motor OMR)

O script [demo/omr_engine_demo.py](demo/omr_engine_demo.py) demonstra a validação defensiva de cabeçalho (anti-bomba de descompressão de 50 MP) e o pipeline de retificação de perspectiva em Python:

```bash
# 1. Clonar o repositório vitrine
git clone https://github.com/ArthurMachado1/saggaz-showcase.git
cd saggaz-showcase

# 2. Ver opções da CLI (funciona apenas com Python 3.11+ stdlib)
python demo/omr_engine_demo.py --help

# 3. Rodar demonstração sintética autocontida (testa trava de 50 MP + fiduciais se OpenCV estiver instalado)
python demo/omr_engine_demo.py --demo

# 4. Testar com uma foto real de cartão-resposta (requer opencv-python e numpy)
pip install opencv-python numpy
python demo/omr_engine_demo.py caminho/para/folha.png
```

---

## 👨‍💻 Equipe, Origem & Direitos

Projeto concebido no **CEFET-MG (Campus Varginha)** e mantido em evolução contínua pós-formatura como produto ativo.
* **Equipe Ativa:** Arthur Machado, João Vitor e Kalleb.
* **Foco deste Portfólio (`ArthurMachado1`):** Engenharia de Software Full-Stack (Laravel/Livewire/Filament), Modelagem Relacional & RLS (PostgreSQL/Supabase), Fluxos de Autenticação/Verificação por E-mail, Microsserviço de Push Notifications e Visão Computacional (OMR).
* **Licença:** [MIT](LICENSE)
