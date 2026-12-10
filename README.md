Português

Cadastro: sistema de cadastro e agenda médica

O Cadastro é um aplicativo desktop desenvolvido em Python, com interface em Tkinter e banco de dados SQLite. Ele nasceu como um formulário simples para registrar pessoas e foi crescendo até virar um sistema completo para organizar cadastros, documentos e consultas médicas em um só lugar, sem precisar de internet, servidor ou instalação de bancos de dados.

Na parte de cadastros, o programa guarda dados pessoais como nome, CPF, RG, e-mail, endereço completo e tipo de moradia. Os campos passam por validação: o CPF é conferido pelos dígitos verificadores e formatado automaticamente, o CEP precisa ter oito números e o sistema não deixa cadastrar dois CPFs iguais. Cada cadastro pode receber um documento pessoal (RG ou CNH) e um comprovante de endereço. Os arquivos são copiados para uma pasta própria do programa e podem ser abertos com um clique. Também é possível editar qualquer cadastro e ocultar os que não são mais usados, sem apagá-los. Eles vão para uma aba separada, de onde podem ser restaurados quando necessário.

A segunda parte do sistema é a agenda médica. É possível cadastrar médicos com CRM e especialidade, indicar quais convênios cada um atende e definir os dias e horários de atendimento da semana. A partir daí, o programa marca consultas ligando o médico a um paciente já cadastrado. Ele recusa datas passadas, avisa quando a consulta cai fora do horário de atendimento e impede que dois pacientes sejam marcados no mesmo médico, dia e horário. Cada consulta aceita uma observação, e as consultas antigas podem ser exibidas ou escondidas. Ao excluir um médico, seus horários e consultas são removidos junto, mantendo o banco consistente.

Do ponto de vista técnico, o projeto usa apenas a biblioteca padrão do Python. O banco SQLite tem tabelas para cadastros, médicos, convênios, horários e consultas, com chaves estrangeiras e restrições de unicidade. O programa também importa automaticamente os dados de uma versão antiga, que guardava tudo em JSON. Com o PyInstaller, ele vira um único arquivo .exe para Windows, que guarda o banco e os anexos ao lado do executável e roda em qualquer computador sem precisar instalar o Python.

Como o sistema lida com dados sensíveis, como CPF, RG e documentos, o banco e a pasta de anexos ficam fora do repositório e nunca devem ser publicados.

English

Cadastro: registration and medical appointment system

Cadastro is a desktop application written in Python, with a Tkinter interface and an SQLite database. It started as a simple form to register people and grew into a complete system to manage records, documents and medical appointments in one place, with no internet connection, server or database installation required.

On the registration side, the program stores personal data such as name, CPF (Brazilian taxpayer ID), RG (national ID), e-mail, full address and housing type. Fields are validated: the CPF is checked against its verification digits and formatted automatically, the ZIP code (CEP) must have eight digits, and the system refuses to register the same CPF twice. Each record can include a personal ID document (RG or driver's license) and a proof of address. Files are copied into a dedicated folder managed by the program and can be opened with one click. Any record can be edited, and records that are no longer in use can be hidden instead of deleted. They move to a separate tab, where they can be restored whenever needed.

The second part of the system is the medical schedule. You can register doctors with their CRM (medical license number) and specialty, set which health insurance plans each one accepts, and define their weekly working days and hours. From there, the program books appointments linking a doctor to an already registered patient. It rejects past dates, warns when an appointment falls outside the doctor's working hours, and prevents two patients from being booked with the same doctor at the same date and time. Each appointment accepts a note, and past appointments can be shown or hidden. Deleting a doctor also removes their hours and appointments, keeping the database consistent.

Technically, the project relies only on Python's standard library. The SQLite database has tables for records, doctors, insurance plans, working hours and appointments, with foreign keys and uniqueness constraints. The program also imports data automatically from an older version that stored everything in JSON. With PyInstaller, it is packaged as a single Windows .exe that keeps the database and attachments next to the executable and runs on any computer without installing Python.

Because the system handles sensitive data such as CPF, RG and documents, the database and the attachments folder stay out of the repository and should never be published.
