# Testar a plataforma no seu computador (sem custos)

Este guia põe a plataforma a funcionar no seu computador, com dados de demonstração. Não precisa de servidor,
domínio nem chave de IA. A análise por IA fica desligada, mas tudo o resto funciona.

## 1. Instalar o Docker Desktop (uma vez)

- Windows / macOS: <https://www.docker.com/products/docker-desktop/> → instalar → abrir o Docker Desktop e
  esperar que diga *Engine running*.
- Linux: instalar o Docker Engine e o plugin `docker compose`.

Requisitos: 8 GB de RAM recomendados e cerca de 5 GB livres em disco.

## 2. Descarregar o projecto

No GitHub, no repositório, carregue em **Code → Download ZIP** e extraia a pasta. Se tiver `git` instalado,
pode usar `git clone` em vez disso.

Abra um terminal **dentro da pasta do projecto** (a que tem o `docker-compose.yml`):
- Windows: abrir a pasta no Explorador, clicar na barra de endereço, escrever `powershell` e Enter.
- macOS: botão direito na pasta → *Novo Terminal na Pasta*.

## 3. Configurar e arrancar

Criar o ficheiro de configuração local (só da primeira vez). No Windows (PowerShell):

```powershell
copy .env.example .env
```

No macOS ou Linux:

```bash
cp .env.example .env
```

Arrancar (a primeira vez demora alguns minutos):

```bash
docker compose up --build -d
```

Abrir no browser: **<http://localhost:5173>**

## 4. Preparar os dados (só da primeira vez)

Carregar 8 oportunidades de demonstração (fictícias, marcadas com `[DEMO]`):

```bash
docker compose exec backend python -m app.cli import-csv data/demo_opportunities.csv
```

Criar o administrador da plataforma (gere o catálogo de oportunidades). A palavra-passe é pedida no terminal:

```bash
docker compose exec backend python -m app.cli create-superuser --email admin@exemplo.org
```

## 5. O que testar

1. **Criar conta** com uma organização e preencher o perfil (país, tipo, sectores).
2. **Painel**: ver as oportunidades recomendadas e os prazos.
3. **Oportunidades**: pesquisar, filtrar, abrir o detalhe e ver "porque aparece aqui".
4. **Pipeline**: adicionar oportunidades e mudar o estado (a preparar, submetida…).
5. **Equipa**: convidar alguém, copiar o link, abrir o link noutro browser (ou janela privada) e criar a
   segunda conta com o email convidado.
6. **Administração** (entrar com a conta de administrador): criar, editar ou importar oportunidades.

## 6. Parar, retomar e recomeçar

| Acção | Comando |
|---|---|
| Parar (os dados ficam guardados) | `docker compose down` |
| Voltar a arrancar | `docker compose up -d` |
| Ver erros do backend | `docker compose logs -f backend` |
| Apagar **todos** os dados e recomeçar do zero | `docker compose down -v` |
| Repor a palavra-passe de alguém | `docker compose exec backend python -m app.cli reset-password --email pessoa@exemplo.org` |

Depois de descarregar uma versão nova do projecto, use `docker compose up --build -d`. As migrações da base de
dados correm sozinhas.

## 7. (Opcional) Mostrar a outras pessoas sem servidor

Enquanto o seu computador estiver ligado, pode dar acesso temporário a testadores com o **Cloudflare Quick
Tunnel**. É gratuito e não precisa de conta.

1. Instalar o `cloudflared`: <https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/>
2. Com a plataforma a correr:

   ```bash
   cloudflared tunnel --url http://localhost:5173
   ```

3. O comando mostra um endereço `https://….trycloudflare.com`. Partilhe esse endereço com os testadores.

Cuidados:
- O endereço muda sempre que reinicia o túnel e só funciona enquanto o comando estiver a correr.
- Esta configuração é de **desenvolvimento**: serve para testes com pessoas de confiança e dados fictícios,
  não para dados reais e sensíveis.
- Para parar o acesso, feche o terminal do túnel (`Ctrl+C`).

## Problemas comuns

- **`port is already allocated`**: outra aplicação no computador usa essa porta. Abra o ficheiro `.env` (por
  exemplo `notepad .env`), mude a porta indicada no erro (`FRONTEND_PORT`, `BACKEND_PORT` ou `DB_PORT`, por
  exemplo `BACKEND_PORT=8001`) e volte a correr `docker compose up -d`. Se mudar `FRONTEND_PORT`, abra o
  browser nessa porta (ex.: `http://localhost:5174`).
- **A página não abre logo**: espere uns segundos depois do `up` (o backend aplica as migrações primeiro). Veja
  `docker compose logs -f backend`.
- **`defina POSTGRES_PASSWORD no .env`**: falta o passo `copy .env.example .env` / `cp .env.example .env`.
