# Cadastro — Sistema de Cadastro e Agenda Médica

🌎 [English](README.md) | **Português (BR)**

Aplicativo desktop feito em **Python + Tkinter** com banco **SQLite** para cadastrar pessoas (com documentos anexados) e gerenciar médicos, seus horários de atendimento, convênios aceitos e consultas. Pode ser empacotado em um único `.exe` para Windows com o PyInstaller.

## Funcionalidades

### Cadastros
- Dados pessoais: nome, CPF, RG, e-mail, país, estado, cidade, bairro, CEP, número da casa e tipo de moradia (casa / apartamento).
- Campos obrigatórios: **nome** e **e-mail**.
- **Validação de CPF** (dígitos verificadores) com formatação automática (`123.456.789-09`) e bloqueio de CPF repetido.
- **Validação de CEP** (8 números) com formatação automática (`12345-678`).
- Anexo de **documento pessoal** (RG/CNH) e **comprovante de endereço**; os arquivos são copiados para a pasta `anexos/` e podem ser abertos pelo programa.
- Edição de cadastros existentes.
- **Ocultar / restaurar** cadastros (a aba "Cadastros Ocultos" mostra um contador atualizado).
- Importação automática do antigo `cadastros.json` para o banco na primeira execução (o arquivo antigo é guardado como `cadastros_importado.json`).

### Médicos e consultas
- Cadastro de médicos com CRM, especialidade e convênios que atendem.
- Horários de atendimento semanais por médico.
- Marcar e cancelar consultas para pacientes cadastrados:
  - validação de data e hora, sem datas passadas;
  - aviso ao marcar fora do horário de atendimento;
  - uma consulta por médico/data/hora (sem horário duplicado);
  - observação opcional e opção de mostrar consultas passadas.
- Ao excluir um médico, seus horários e consultas também são removidos (`ON DELETE CASCADE`).

## Interface

| Aba | Função |
|---|---|
| **Cadastro** | Formulário para cadastrar uma nova pessoa |
| **Visualizar Cadastros** | Listar, editar, ocultar e abrir anexos |
| **Cadastros Ocultos** | Cadastros ocultos (restaurar / editar) |
| **Médicos** | Médicos, horários de atendimento e consultas |

## Tecnologias

- Python 3 (apenas biblioteca padrão)
- Tkinter / ttk para a interface
- SQLite (`sqlite3`) para armazenamento
- PyInstaller para gerar o executável

## Estrutura do projeto

```
.
├── Cadastro.py              # Aplicativo principal (arquivo único)
├── gerar_exe_cadastro.bat   # Script do Windows que gera o .exe
├── Cadastro.spec            # Especificação do PyInstaller (gerada)
├── cadastros.db             # Banco SQLite (criado ao executar)
└── anexos/                  # Documentos anexados (criada ao executar)
```

## Banco de dados

| Tabela | Descrição |
|---|---|
| `cadastros` | Pessoas (CPF único, flag de oculto, nomes dos anexos) |
| `medicos` | Médicos (nome, CRM único, especialidade) |
| `convenios` | Convênios (nome único, sem diferenciar maiúsculas) |
| `medico_convenio` | Médico ↔ convênio (muitos para muitos) |
| `horarios` | Horários semanais de cada médico |
| `consultas` | Consultas (única por médico + data + hora) |

## Executando pelo código-fonte

Requer Python 3 com Tkinter (já incluído nos instaladores padrão do Windows/macOS).

```bash
python Cadastro.py
```

## Gerando o executável (Windows)

Dê dois cliques em `gerar_exe_cadastro.bat`, ou rode:

```bash
python -m pip install pyinstaller
python -m PyInstaller --onefile --noconsole --name Cadastro Cadastro.py
```

O resultado fica em `dist\Cadastro.exe`. Rodando como `.exe`, o banco e os anexos ficam salvos **ao lado do executável**.

## Aviso de privacidade

O `cadastros.db` e a pasta `anexos/` contêm dados pessoais (CPF, RG, documentos). **Não envie para um repositório público** — coloque no `.gitignore`:

```
cadastros.db
cadastros.json
cadastros_importado.json
anexos/
build/
dist/
```
