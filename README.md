# Loja-MES Aupro4000: Loja (ERP) e MES da AUPRO4000

Loja de aula em cima da bancada **AUPRO4000** (Exxer, CLP S7-1200), em **dois sistemas**: na **Loja** (o ERP) o aluno
compra uma batelada de água aquecida e a Loja emite a ordem de produção; o **MES** sequencia a fila e entrega ao CLP
um pedido por vez, e a bancada produz. Qualidade, rastreabilidade, certificado e OEE no fim. Tudo offline, num PC
da escola, como serviços do Windows (sem Docker; o Docker Compose fica como alternativa): Loja em
http://localhost:8080, MES em http://localhost:8081.

- **Por que e o quê:** [ROTEIRO.md](ROTEIRO.md)
- **Instalar e configurar:** [docs/instalacao.md](docs/instalacao.md)
- **Supervisório BlueplantX:** instalado junto pelo `instalar.bat` (PC separado: `instalar.bat -SoSupervisorio`); guia em [docs/supervisorio.md](docs/supervisorio.md) ([PDF](<docs/pdf/AUPRO4000 - Instalação do supervisório.pdf>))
- **Dar a aula:** [Guia da aula (PDF, 2 páginas)](<docs/pdf/AUPRO4000 - Guia da aula.pdf>); fonte em [docs/guia-aula.md](docs/guia-aula.md)
- **Programa do CLP:** [docs/programa-clp.md](docs/programa-clp.md) e o DB para o TIA Portal em [docs/clp/MES.db](docs/clp/MES.db)
- **Para agentes de IA:** [AGENTS.md](AGENTS.md)

## Rápido

Instalação no Windows, sem Docker (o padrão):

```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\montar-pacote.ps1   # no PC de desenvolvimento
# -> dist\AUPRO4000-instalador-<versão>.zip (Node 24, MariaDB LTS e WinSW dentro, ~80 MB)
```

No PC do equipamento (o PC da bancada, que roda tudo), extraia o zip e dê dois cliques no **`instalar.bat`** (pede
administrador uma vez): instala o programa em `C:\Program Files\AUPRO4000`, o banco e os serviços, libera o firewall,
instala o supervisório BlueplantX (se o BlueplantX 10.1 estiver instalado; senão avisa, e basta rodar o
`instalar.bat` de novo depois), cria os atalhos **AUPRO4000 Loja**, **AUPRO4000 MES** e **AUPRO4000 Supervisório**
na área de trabalho e mostra os endereços. Opções: `-SemSupervisorio`, `-SoSupervisorio` (PC separado),
`-SemAtalhos`, `-Docker`, `-WhatIf`. `abrir.bat` abre as duas telas, `parar.bat` para, `backup.bat` exporta as bases, `desinstalar.bat` remove (os dados
em `C:\ProgramData\AUPRO4000` ficam). Rodar o `instalar.bat` de um pacote novo atualiza, mantendo o banco e a
configuração. Detalhes em [docs/instalacao.md](docs/instalacao.md).

| Serviço do Windows | O quê |
|---|---|
| `AUPRO4000-Loja` | API do ERP + tela da Loja (vitrine, pedidos, faturas, catálogo, certificado), porta 8080 |
| `AUPRO4000-MES` | API do MES + tela do MES (fila, bancada, qualidade, indicadores, configuração da bancada), porta 8081 |
| `AUPRO4000-Gateway` | o único que fala com o CLP (driver simulado ou S7); só o MES fala com ele; só em 127.0.0.1 |
| `AUPRO4000-MariaDB` | um MariaDB com duas bases, `loja` e `mes`, um usuário para cada; só em 127.0.0.1 |

Alternativa com Docker (na pasta do projeto): `instalar.bat -Docker`, ou

```
docker compose up -d --build     # loja, mes, gateway, banco (MySQL 8.4); Loja :8080, MES :8081
```

A Loja fala com o MES só por HTTP (contrato no [ROTEIRO](ROTEIRO.md), seção 3.5).

Desenvolvimento (Node 24):

```
npm install
npm test                         # domínio, contrato do CLP, simulador, servidor, Loja
npm run tipos                    # checagem de tipos
npm run ponta-a-ponta -- http://localhost:8080 http://localhost:8081   # pilha no ar, simulador (reinicia a aula)
npm run manuais                  # gera os PDFs dos manuais de docs/ em docs/pdf/
```

- **Outras portas** (a 8080 ou a 8081 já em uso no PC): `instalar.bat -PortaLoja 8090 -PortaMes 8091`; no Docker,
  `PORTA_LOJA=8090 PORTA_MES=8091 docker compose up -d --build`,
  ou de vez num `.env` na raiz (copie o `.env.example`; fica fora do git), e passe os mesmos endereços ao `ponta-a-ponta`. Uma pilha de teste ao lado da padrão sobe com outro nome de
  projeto (`docker compose -p <nome> up`; o padrão, fixo no `docker-compose.yml`, é `loja-mes-aupro4000`); informe o
  mesmo nome em `COMPOSE_PROJECT_NAME` ao rodar o teste.
- **Telas:** claro e escuro (botão no topo; sem escolha, segue o sistema operacional), pt, en e es, do celular ao
  projetor da sala. Sem biblioteca de componentes nem arquivo de CDN: o comum fica em `packages/interface`.
- **Códigos de alarme e de recusa do CLP:** só em `packages/contrato-clp/src/codigos.ts` (tabela no
  [programa do CLP](docs/programa-clp.md), seção 6). As APIs devolvem o código (`bancada.alarme`, `ordem.recusa`);
  o texto é das telas (`alarme` e `recusa` nos arquivos de i18n).
- **Falhas do simulador** (tela Bancada do MES, só com o driver simulado): congelar o CLP, abortar a batelada,
  simular um alarme (PSH-103) e voltar ao normal.
- O driver `s7` é testado contra um servidor S7 de teste (`apps/gateway/src/teste/`), uma imitação: não vale como
  prova numa CPU.
