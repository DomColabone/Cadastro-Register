# Cadastro — Registration & Medical Appointment System
### Cadastro — Sistema de Cadastro e Agenda Médica

![Python](https://img.shields.io/badge/Python-3-blue?logo=python&logoColor=white)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter-informational)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)

**Language / Idioma:** [🇬🇧 English](#-english) · [🇧🇷 Português](#-português-br)

---

<a name="-english"></a>
## 🇬🇧 English

A desktop application built with **Python + Tkinter** and **SQLite** to register people (with attached documents) and to manage doctors, their working hours, accepted health insurance plans and appointments. It can be packaged as a single Windows `.exe` with PyInstaller.

### Features

**Registrations**
- Personal data: name, CPF, RG, e-mail, country, state, city, neighborhood, ZIP code (CEP), house number and housing type (house / apartment).
- Required fields: **name** and **e-mail**.
- **CPF validation** (check digits) with automatic formatting (`123.456.789-09`) and duplicate detection.
- **CEP validation** (8 digits) with automatic formatting (`12345-678`).
- Attach a **personal ID** (RG/CNH) and a **proof of address**; files are copied into the `anexos/` folder and can be opened from the app.
- Edit existing registrations.
- **Hide / restore** registrations (a separate tab keeps a live counter).
- Automatic import of a legacy `cadastros.json` on first run.

**Doctors & appointments**
- Register doctors with CRM, specialty and accepted health insurance plans.
- Define weekly working hours per doctor.
- Book and cancel appointments for registered patients:
  - date/time validation, no past dates;
  - warning when booking outside working hours;
  - no double booking (one appointment per doctor/date/time);
  - optional notes and a toggle to show past appointments.
- Deleting a doctor also removes their hours and appointments (`ON DELETE CASCADE`).

### Interface

| Tab | Purpose |
|---|---|
| **Cadastro** | Form to register a new person |
| **Visualizar Cadastros** | List, edit, hide and open attachments |
| **Cadastros Ocultos** | Hidden registrations (restore / edit) |
| **Médicos** | Doctors, working hours and appointments |

### Tech stack
Python 3 (standard library only) · Tkinter/ttk · SQLite (`sqlite3`) · PyInstaller

### Project structure

```
.
├── Cadastro.py              # Main application (single file)
├── gerar_exe_cadastro.bat   # Windows script that builds the .exe
├── .gitignore
└── README.md
```

Created at runtime: `cadastros.db` (database) and `anexos/` (attached files).

### Database

| Table | Description |
|---|---|
| `cadastros` | People (unique CPF, hidden flag, attachment file names) |
| `medicos` | Doctors (name, unique CRM, specialty) |
| `convenios` | Health insurance plans (case-insensitive unique name) |
| `medico_convenio` | Doctor ↔ insurance plan (many-to-many) |
| `horarios` | Weekly working hours per doctor |
| `consultas` | Appointments (unique per doctor + date + time) |

### Getting started

Requires Python 3 with Tkinter (included in the standard Windows/macOS installers).

```bash
git clone https://github.com/<your-user>/<your-repo>.git
cd <your-repo>
python Cadastro.py
```

### Build the executable (Windows)

Double-click `gerar_exe_cadastro.bat`, or run:

```bash
python -m pip install pyinstaller
python -m PyInstaller --onefile --noconsole --name Cadastro Cadastro.py
```

The result is `dist\Cadastro.exe`. When running as an `.exe`, the database and attachments are stored next to the executable.

### ⚠️ Privacy

`cadastros.db` and `anexos/` contain personal data (CPF, RG, documents). They are listed in `.gitignore` — **never commit them**.

### License
Add a license of your choice (e.g. MIT) in a `LICENSE` file.

---

<a name="-português-br"></a>
## 🇧🇷 Português (BR)

Aplicativo desktop feito em **Python + Tkinter** com banco **SQLite** para cadastrar pessoas (com documentos anexados) e gerenciar médicos, seus horários de atendimento, convênios aceitos e consultas. Pode ser empacotado em um único `.exe` para Windows com o PyInstaller.

### Funcionalidades

**Cadastros**
- Dados pessoais: nome, CPF, RG, e-mail, país, estado, cidade, bairro, CEP, número da casa e tipo de moradia (casa / apartamento).
- Campos obrigatórios: **nome** e **e-mail**.
- **Validação de CPF** (dígitos verificadores) com formatação automática (`123.456.789-09`) e bloqueio de CPF repetido.
- **Validação de CEP** (8 números) com formatação automática (`12345-678`).
- Anexo de **documento pessoal** (RG/CNH) e **comprovante de endereço**; os arquivos são copiados para a pasta `anexos/` e podem ser abertos pelo programa.
- Edição de cadastros existentes.
- **Ocultar / restaurar** cadastros (uma aba separada mostra um contador atualizado).
- Importação automática de um `cadastros.json` antigo na primeira execução.

**Médicos e consultas**
- Cadastro de médicos com CRM, especialidade e convênios que atendem.
- Horários de atendimento semanais por médico.
- Marcar e cancelar consultas para pacientes cadastrados:
  - validação de data e hora, sem datas passadas;
  - aviso ao marcar fora do horário de atendimento;
  - sem horário duplicado (uma consulta por médico/data/hora);
  - observação opcional e opção de mostrar consultas passadas.
- Ao excluir um médico, seus horários e consultas também são removidos (`ON DELETE CASCADE`).

### Interface

| Aba | Função |
|---|---|
| **Cadastro** | Formulário para cadastrar uma nova pessoa |
| **Visualizar Cadastros** | Listar, editar, ocultar e abrir anexos |
| **Cadastros Ocultos** | Cadastros ocultos (restaurar / editar) |
| **Médicos** | Médicos, horários de atendimento e consultas |

### Tecnologias
Python 3 (apenas biblioteca padrão) · Tkinter/ttk · SQLite (`sqlite3`) · PyInstaller

### Estrutura do projeto

```
.
├── Cadastro.py              # Aplicativo principal (arquivo único)
├── gerar_exe_cadastro.bat   # Script do Windows que gera o .exe
├── .gitignore
└── README.md
```

Criados ao executar: `cadastros.db` (banco de dados) e `anexos/` (arquivos anexados).

### Banco de dados

| Tabela | Descrição |
|---|---|
| `cadastros` | Pessoas (CPF único, flag de oculto, nomes dos anexos) |
| `medicos` | Médicos (nome, CRM único, especialidade) |
| `convenios` | Convênios (nome único, sem diferenciar maiúsculas) |
| `medico_convenio` | Médico ↔ convênio (muitos para muitos) |
| `horarios` | Horários semanais de cada médico |
| `consultas` | Consultas (única por médico + data + hora) |

### Como usar

Requer Python 3 com Tkinter (já incluído nos instaladores padrão do Windows/macOS).

```bash
git clone https://github.com/<seu-usuario>/<seu-repositorio>.git
cd <seu-repositorio>
python Cadastro.py
```

### Gerando o executável (Windows)

Dê dois cliques em `gerar_exe_cadastro.bat`, ou rode:

```bash
python -m pip install pyinstaller
python -m PyInstaller --onefile --noconsole --name Cadastro Cadastro.py
```

O resultado fica em `dist\Cadastro.exe`. Rodando como `.exe`, o banco e os anexos ficam ao lado do executável.

### ⚠️ Privacidade

O `cadastros.db` e a pasta `anexos/` contêm dados pessoais (CPF, RG, documentos). Eles estão no `.gitignore` — **nunca envie para o GitHub**.

### Licença
Adicione uma licença de sua escolha (ex.: MIT) em um arquivo `LICENSE`.
