import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import ttk, messagebox, filedialog

# Quando vira .exe, os dados ficam ao lado do executável (não na pasta temporária).
PASTA = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
ARQUIVO_BD = PASTA / "cadastros.db"      # banco de dados SQLite com os cadastros
ARQUIVO_JSON = PASTA / "cadastros.json"  # versão antiga: é importada para o banco na primeira vez
PASTA_ANEXOS = PASTA / "anexos"      # cópias dos documentos e comprovantes

# Campos do cadastro: (nome interno, rótulo na tela)
CAMPOS = [
    ("Nome", "Nome:"),
    ("CPF", "CPF:"),
    ("RG", "RG:"),
    ("Email", "E-mail:"),
    ("Estado", "Estado:"),
    ("Cidade", "Cidade:"),
    ("País", "País:"),
    ("Bairro", "Bairro:"),
    ("CEP", "CEP da rua:"),
    ("Número", "Número da casa:"),
    ("Tipo", "Tipo de moradia:"),
]
# Arquivos anexados ao cadastro
CAMPOS_ANEXO = [
    ("Documento", "Documento pessoal (RG/CNH):"),
    ("Comprovante", "Comprovante de endereço:"),
]
CHAVES_ANEXO = [chave for chave, _ in CAMPOS_ANEXO]
COLUNAS = [chave for chave, _ in CAMPOS + CAMPOS_ANEXO]
TIPOS_MORADIA = ["Casa", "Apartamento"]
LARGURAS = {"Estado": 90, "CPF": 110, "RG": 100, "CEP": 90, "Número": 70, "Tipo": 100,
            "Documento": 90, "Comprovante": 100}  # as demais ficam com 120

# Lista com os cadastros carregados do banco (espelho do que está no banco de dados)
# Cada cadastro tem o campo "Oculto": False = aparece na lista, True = vai para a aba de ocultos
cadastros = []

# Dias da semana na ordem de date.weekday() (0 = segunda)
DIAS_SEMANA = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]

# Médicos carregados do banco: {"id", "Nome", "CRM", "Especialidade", "Convênios": [nomes]}
medicos = []


# ---------------------------------------------------------------------------
# Banco de dados (SQLite)
# ---------------------------------------------------------------------------

# nome do campo no programa -> nome da coluna no banco
COLUNA_BD = {
    "Nome": "nome", "CPF": "cpf", "RG": "rg", "Email": "email", "Estado": "estado",
    "Cidade": "cidade", "País": "pais", "Bairro": "bairro", "CEP": "cep",
    "Número": "numero", "Tipo": "tipo", "Documento": "documento",
    "Comprovante": "comprovante", "Oculto": "oculto",
}
con = None  # conexão com o banco, aberta quando o programa inicia


def abrir_banco():
    """Abre (ou cria) o banco e a tabela de cadastros."""
    global con
    con = sqlite3.connect(ARQUIVO_BD)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")  # para apagar um médico junto com seus horários e consultas
    con.execute("""CREATE TABLE IF NOT EXISTS cadastros (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL, cpf TEXT UNIQUE, rg TEXT, email TEXT NOT NULL,
        estado TEXT, cidade TEXT, pais TEXT, bairro TEXT, cep TEXT,
        numero TEXT, tipo TEXT, documento TEXT, comprovante TEXT,
        oculto INTEGER NOT NULL DEFAULT 0)""")
    con.commit()
    criar_tabelas_agenda()
    importar_json_antigo()


def criar_tabelas_agenda():
    """Cria (se ainda não existirem) as tabelas de médicos, convênios, horários e consultas.
    Os cadastros que já estão no banco não são alterados."""
    con.executescript("""
        CREATE TABLE IF NOT EXISTS medicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL, crm TEXT UNIQUE, especialidade TEXT);
        CREATE TABLE IF NOT EXISTS convenios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE COLLATE NOCASE);
        CREATE TABLE IF NOT EXISTS medico_convenio (
            medico_id INTEGER NOT NULL REFERENCES medicos(id) ON DELETE CASCADE,
            convenio_id INTEGER NOT NULL REFERENCES convenios(id) ON DELETE CASCADE,
            PRIMARY KEY (medico_id, convenio_id));
        CREATE TABLE IF NOT EXISTS horarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            medico_id INTEGER NOT NULL REFERENCES medicos(id) ON DELETE CASCADE,
            dia_semana INTEGER NOT NULL, inicio TEXT NOT NULL, fim TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS consultas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            medico_id INTEGER NOT NULL REFERENCES medicos(id) ON DELETE CASCADE,
            cadastro_id INTEGER NOT NULL REFERENCES cadastros(id),
            data TEXT NOT NULL, hora TEXT NOT NULL, obs TEXT,
            UNIQUE (medico_id, data, hora));
    """)


def valores_para_bd(cadastro):
    """Valores do cadastro na mesma ordem das colunas. CPF vazio vira NULL (vários podem ficar sem CPF)."""
    saida = []
    for chave in COLUNA_BD:
        valor = cadastro.get(chave, "")
        if chave == "Oculto":
            valor = int(bool(valor))
        elif chave == "CPF":
            valor = valor or None
        saida.append(valor)
    return tuple(saida)


def importar_json_antigo():
    """Se existir o cadastros.json da versão antiga e o banco estiver vazio, importa os cadastros."""
    if not ARQUIVO_JSON.exists() or con.execute("SELECT COUNT(*) FROM cadastros").fetchone()[0]:
        return
    try:
        dados = json.loads(ARQUIVO_JSON.read_text(encoding="utf-8"))
        if not isinstance(dados, list):
            raise ValueError("formato inesperado")
    except (ValueError, OSError):
        messagebox.showwarning("Aviso", "Não consegui ler o cadastros.json antigo, então ele não foi importado.")
        return
    colunas = ", ".join(COLUNA_BD.values())
    marcas = ", ".join("?" * len(COLUNA_BD))
    importados = ignorados = 0
    for item in dados:
        if not isinstance(item, dict) or not item.get("Nome") or not item.get("Email"):
            ignorados += 1
            continue
        try:
            con.execute(f"INSERT INTO cadastros ({colunas}) VALUES ({marcas})", valores_para_bd(item))
            importados += 1
        except sqlite3.IntegrityError:  # CPF repetido
            ignorados += 1
    con.commit()
    try:
        ARQUIVO_JSON.replace(PASTA / "cadastros_importado.json")  # guarda como cópia de segurança
    except OSError:
        pass
    texto = f"{importados} cadastro(s) do arquivo antigo foram importados para o banco de dados."
    if ignorados:
        texto += f"\n{ignorados} foram ignorados (sem nome/e-mail ou com CPF repetido)."
    messagebox.showinfo("Importação concluída", texto)


def carregar_cadastros():
    """Lê todos os cadastros do banco, na ordem em que foram criados."""
    lista = []
    for linha in con.execute("SELECT * FROM cadastros ORDER BY id"):
        cadastro = {chave: (linha[col] if linha[col] is not None else "")
                    for chave, col in COLUNA_BD.items() if chave != "Oculto"}
        cadastro["Oculto"] = bool(linha["oculto"])
        cadastro["id"] = linha["id"]
        lista.append(cadastro)
    return lista


def gravar_novo(cadastro):
    colunas = ", ".join(COLUNA_BD.values())
    marcas = ", ".join("?" * len(COLUNA_BD))
    cursor = con.execute(f"INSERT INTO cadastros ({colunas}) VALUES ({marcas})", valores_para_bd(cadastro))
    con.commit()
    cadastro["id"] = cursor.lastrowid


def gravar_edicao(cadastro):
    atribuicoes = ", ".join(f"{col} = ?" for col in COLUNA_BD.values())
    con.execute(f"UPDATE cadastros SET {atribuicoes} WHERE id = ?", valores_para_bd(cadastro) + (cadastro["id"],))
    con.commit()


def gravar_oculto(ids, oculto):
    con.executemany("UPDATE cadastros SET oculto = ? WHERE id = ?", [(int(oculto), i) for i in ids])
    con.commit()


def carregar_medicos():
    """Lê os médicos (em ordem alfabética) com a lista de convênios que cada um atende."""
    lista = []
    for linha in con.execute("SELECT * FROM medicos ORDER BY nome COLLATE NOCASE"):
        convenios = [c["nome"] for c in con.execute(
            "SELECT c.nome FROM convenios c JOIN medico_convenio mc ON mc.convenio_id = c.id "
            "WHERE mc.medico_id = ? ORDER BY c.nome COLLATE NOCASE", (linha["id"],))]
        lista.append({"id": linha["id"], "Nome": linha["nome"], "CRM": linha["crm"] or "",
                      "Especialidade": linha["especialidade"] or "", "Convênios": convenios})
    return lista


def listar_convenios():
    return [c["nome"] for c in con.execute("SELECT nome FROM convenios ORDER BY nome COLLATE NOCASE")]


def gravar_medico(medico):
    """Grava um médico novo (sem "id") ou a edição de um existente, junto com seus convênios."""
    dados = (medico["Nome"], medico["CRM"] or None, medico["Especialidade"])
    if medico.get("id"):
        con.execute("UPDATE medicos SET nome = ?, crm = ?, especialidade = ? WHERE id = ?",
                    dados + (medico["id"],))
    else:
        medico["id"] = con.execute(
            "INSERT INTO medicos (nome, crm, especialidade) VALUES (?, ?, ?)", dados).lastrowid
    con.execute("DELETE FROM medico_convenio WHERE medico_id = ?", (medico["id"],))
    for nome in medico["Convênios"]:
        con.execute("INSERT OR IGNORE INTO convenios (nome) VALUES (?)", (nome,))
        convenio_id = con.execute("SELECT id FROM convenios WHERE nome = ?", (nome,)).fetchone()["id"]
        con.execute("INSERT INTO medico_convenio (medico_id, convenio_id) VALUES (?, ?)",
                    (medico["id"], convenio_id))
    limpar_convenios_sem_medico()
    con.commit()


def apagar_medico(medico_id):
    con.execute("DELETE FROM medicos WHERE id = ?", (medico_id,))  # leva horários e consultas junto
    limpar_convenios_sem_medico()
    con.commit()


def limpar_convenios_sem_medico():
    con.execute("DELETE FROM convenios WHERE id NOT IN (SELECT convenio_id FROM medico_convenio)")


def carregar_horarios(medico_id):
    return con.execute("SELECT * FROM horarios WHERE medico_id = ? ORDER BY dia_semana, inicio",
                       (medico_id,)).fetchall()


def gravar_horario(medico_id, dia_semana, inicio, fim):
    con.execute("INSERT INTO horarios (medico_id, dia_semana, inicio, fim) VALUES (?, ?, ?, ?)",
                (medico_id, dia_semana, inicio, fim))
    con.commit()


def apagar_horario(horario_id):
    con.execute("DELETE FROM horarios WHERE id = ?", (horario_id,))
    con.commit()


def carregar_consultas(medico_id, incluir_passadas):
    """Consultas marcadas do médico, com o nome do paciente, da mais próxima para a mais distante."""
    sql = ("SELECT c.id, c.data, c.hora, c.obs, p.nome FROM consultas c "
           "JOIN cadastros p ON p.id = c.cadastro_id WHERE c.medico_id = ?")
    parametros = [medico_id]
    if not incluir_passadas:
        sql += " AND c.data >= ?"
        parametros.append(date.today().isoformat())
    return con.execute(sql + " ORDER BY c.data, c.hora", parametros).fetchall()


def gravar_consulta(medico_id, cadastro_id, data_iso, hora, obs):
    con.execute("INSERT INTO consultas (medico_id, cadastro_id, data, hora, obs) VALUES (?, ?, ?, ?, ?)",
                (medico_id, cadastro_id, data_iso, hora, obs))
    con.commit()


def apagar_consulta(consulta_id):
    con.execute("DELETE FROM consultas WHERE id = ?", (consulta_id,))
    con.commit()


def tentar(acao, *args, msg_duplicado="Já existe um cadastro com este CPF."):
    """Executa uma gravação no banco. Devolve True se deu certo; senão avisa e devolve False."""
    try:
        acao(*args)
        return True
    except sqlite3.IntegrityError:
        con.rollback()
        messagebox.showwarning("Não foi possível salvar", msg_duplicado)
    except sqlite3.Error as erro:
        con.rollback()
        messagebox.showerror("Erro no banco de dados", f"Não consegui salvar:\n{erro}")
    return False


# ---------------------------------------------------------------------------
# Campo para escolher um arquivo (documento / comprovante)
# ---------------------------------------------------------------------------

class SeletorArquivo(tk.Frame):
    """Mostra o nome do arquivo escolhido, com botões Escolher e Remover.
    .get() devolve o caminho escolhido (ou o nome do arquivo já guardado em 'anexos')."""

    def __init__(self, pai):
        super().__init__(pai)
        self.valor = ""
        self.rotulo = tk.Label(self, text="Nenhum arquivo", width=24, anchor="w", fg="gray")
        self.rotulo.pack(side="left")
        tk.Button(self, text="Escolher...", command=self.escolher).pack(side="left", padx=2)
        tk.Button(self, text="Remover", command=lambda: self.set("")).pack(side="left")

    def escolher(self):
        caminho = filedialog.askopenfilename(
            title="Escolha o arquivo", parent=self.winfo_toplevel(),
            filetypes=[("Imagens e PDF", "*.pdf *.jpg *.jpeg *.png"), ("Todos os arquivos", "*.*")])
        if caminho:
            self.set(caminho)

    def get(self):
        return self.valor

    def set(self, valor):
        self.valor = valor
        nome = os.path.basename(valor) if valor else ""
        self.rotulo.config(text=nome or "Nenhum arquivo", fg="black" if nome else "gray")


# ---------------------------------------------------------------------------
# Funções auxiliares dos campos
# ---------------------------------------------------------------------------

def criar_campos(pai):
    """Cria os rótulos e campos de preenchimento dentro de 'pai' e devolve {nome: widget}."""
    widgets = {}
    for linha, (chave, rotulo) in enumerate(CAMPOS + CAMPOS_ANEXO):
        tk.Label(pai, text=rotulo).grid(row=linha, column=0, sticky="e", padx=5, pady=2)
        if chave == "Tipo":
            widget = ttk.Combobox(pai, values=TIPOS_MORADIA, state="readonly", width=17)
            widget.set(TIPOS_MORADIA[0])
        elif chave in CHAVES_ANEXO:
            widget = SeletorArquivo(pai)
        else:
            widget = tk.Entry(pai)
        widget.grid(row=linha, column=1, padx=5, pady=2, sticky="w")
        widgets[chave] = widget
    return widgets


def definir_valor(widget, valor):
    if isinstance(widget, (ttk.Combobox, SeletorArquivo)):
        widget.set(valor)
    else:
        widget.delete(0, tk.END)
        widget.insert(0, valor)


def formatar_cep(texto):
    """Devolve (valido, cep_formatado). Aceita vazio; senão exige 8 números (ex.: 12345-678)."""
    if not texto.strip():
        return True, ""
    digitos = "".join(c for c in texto if c.isdigit())
    if len(digitos) != 8:
        return False, texto
    return True, f"{digitos[:5]}-{digitos[5:]}"


def formatar_cpf(texto):
    """Devolve (valido, cpf_formatado). Aceita vazio; senão confere os 11 números e os dígitos
    verificadores (ex.: 123.456.789-09)."""
    if not texto.strip():
        return True, ""
    d = "".join(c for c in texto if c.isdigit())
    if len(d) != 11 or d == d[0] * 11:
        return False, texto
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10 % 11) % 10 != int(d[n]):
            return False, texto
    return True, f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"


def validar(valores, parent=None, ignorar=None):
    """Confere os campos obrigatórios, o CEP e o CPF. Devolve True se estiver tudo certo
    (e já deixa CEP e CPF formatados dentro de 'valores'). 'ignorar' é a posição do cadastro
    que está sendo editado, para não acusar o CPF dele mesmo como repetido."""
    if not valores["Nome"] or not valores["Email"]:
        messagebox.showwarning("Campos obrigatórios", "Nome e E-mail são obrigatórios.", parent=parent)
        return False
    cep_ok, cep = formatar_cep(valores["CEP"])
    if not cep_ok:
        messagebox.showwarning("CEP inválido", "Digite o CEP com 8 números, por exemplo 12345-678.",
                               parent=parent)
        return False
    cpf_ok, cpf = formatar_cpf(valores["CPF"])
    if not cpf_ok:
        messagebox.showwarning("CPF inválido", "Confira o CPF: são 11 números, por exemplo 123.456.789-09.",
                               parent=parent)
        return False
    if cpf:
        for i, outro in enumerate(cadastros):
            if i != ignorar and outro.get("CPF") == cpf:
                messagebox.showwarning("CPF já cadastrado",
                                       f"Já existe um cadastro com este CPF: {outro.get('Nome', '')}.",
                                       parent=parent)
                return False
    valores["CEP"] = cep
    valores["CPF"] = cpf
    return True


def guardar_anexo(valor, nome, tipo):
    """Copia o arquivo escolhido para a pasta 'anexos' e devolve só o nome da cópia.
    Se 'valor' já for um nome guardado (ou vazio), devolve como está."""
    if not valor or not os.path.isabs(valor):
        return valor
    PASTA_ANEXOS.mkdir(exist_ok=True)
    base = "".join(c if c.isalnum() else "_" for c in nome)[:30] or "cadastro"
    destino = PASTA_ANEXOS / f"{base}_{tipo}_{datetime.now():%Y%m%d_%H%M%S}{Path(valor).suffix.lower()}"
    shutil.copy2(valor, destino)
    return destino.name


def preparar_anexos(valores, parent=None):
    """Guarda os arquivos escolhidos na pasta 'anexos'. Devolve False se não conseguir copiar."""
    try:
        for chave in CHAVES_ANEXO:
            valores[chave] = guardar_anexo(valores[chave], valores["Nome"], chave.lower())
    except OSError as erro:
        messagebox.showerror("Erro ao anexar", f"Não consegui copiar o arquivo:\n{erro}", parent=parent)
        return False
    return True


# ---------------------------------------------------------------------------
# Ações
# ---------------------------------------------------------------------------

def cadastrar():
    valores = {chave: widget.get() for chave, widget in campos_cadastro.items()}
    if not validar(valores) or not preparar_anexos(valores):
        return

    valores["Oculto"] = False
    if not tentar(gravar_novo, valores):
        return
    cadastros.append(valores)
    messagebox.showinfo("Sucesso", "Cadastro realizado com sucesso!")
    atualizar_visualizacao()
    limpar_campos()


def limpar_campos():
    for chave, widget in campos_cadastro.items():
        if chave == "Tipo":
            widget.set(TIPOS_MORADIA[0])
        elif chave in CHAVES_ANEXO:
            widget.set("")
        else:
            widget.delete(0, tk.END)


def texto_celula(cadastro, coluna):
    valor = cadastro.get(coluna, "")
    if coluna in CHAVES_ANEXO:
        return "Anexado" if valor else "—"
    return valor


def atualizar_visualizacao():
    # Limpa as duas tabelas
    for tabela in (tree, tree_ocultos):
        for item in tabela.get_children():
            tabela.delete(item)

    # Cadastros normais na tabela principal, ocultos na tabela de ocultos.
    # O "iid" é a posição do cadastro na lista, para saber qual foi selecionado.
    qtd_ocultos = 0
    for i, cadastro in enumerate(cadastros):
        valores = tuple(texto_celula(cadastro, c) for c in COLUNAS)
        if cadastro["Oculto"]:
            tree_ocultos.insert("", "end", iid=str(i), values=valores)
            qtd_ocultos += 1
        else:
            tree.insert("", "end", iid=str(i), values=valores)

    # Mostra a quantidade de ocultos no título da aba
    notebook.tab(aba_ocultos, text=f"Cadastros Ocultos ({qtd_ocultos})")


def ocultar_selecionados():
    selecionados = tree.selection()
    if not selecionados:
        messagebox.showwarning("Nada selecionado", "Selecione um ou mais cadastros para ocultar.")
        return
    if not tentar(gravar_oculto, [cadastros[int(iid)]["id"] for iid in selecionados], True):
        return
    for iid in selecionados:
        cadastros[int(iid)]["Oculto"] = True
    atualizar_visualizacao()


def restaurar_selecionados():
    selecionados = tree_ocultos.selection()
    if not selecionados:
        messagebox.showwarning("Nada selecionado", "Selecione um ou mais cadastros para restaurar.")
        return
    if not tentar(gravar_oculto, [cadastros[int(iid)]["id"] for iid in selecionados], False):
        return
    for iid in selecionados:
        cadastros[int(iid)]["Oculto"] = False
    atualizar_visualizacao()


def abrir_anexo(tabela, chave):
    """Abre o documento ou o comprovante do cadastro selecionado no programa padrão do Windows."""
    selecionados = tabela.selection()
    if len(selecionados) != 1:
        messagebox.showwarning("Selecione um cadastro", "Selecione exatamente um cadastro.")
        return
    nome_arquivo = cadastros[int(selecionados[0])].get(chave, "")
    if not nome_arquivo:
        messagebox.showwarning("Sem arquivo", "Este cadastro não tem esse arquivo anexado.")
        return
    caminho = PASTA_ANEXOS / nome_arquivo
    if not caminho.exists():
        messagebox.showwarning("Arquivo não encontrado",
                               f"Não achei o arquivo na pasta 'anexos':\n{caminho}")
        return
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(caminho))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(caminho)])
        else:
            subprocess.Popen(["xdg-open", str(caminho)])
    except OSError as erro:
        messagebox.showerror("Erro", f"Não consegui abrir o arquivo:\n{erro}")


def editar_selecionado(tabela):
    """Abre uma janela para editar o cadastro selecionado na tabela informada."""
    selecionados = tabela.selection()
    if len(selecionados) != 1:
        messagebox.showwarning("Selecione um cadastro",
                               "Selecione exatamente um cadastro para editar.")
        return

    indice = int(selecionados[0])
    cadastro = cadastros[indice]

    janela_edicao = tk.Toplevel(janela)
    janela_edicao.title("Editar Cadastro")
    janela_edicao.transient(janela)
    janela_edicao.grab_set()  # bloqueia a janela principal enquanto edita

    campos_edicao = criar_campos(janela_edicao)
    for chave, widget in campos_edicao.items():
        definir_valor(widget, cadastro.get(chave, ""))

    def salvar():
        valores = {chave: widget.get() for chave, widget in campos_edicao.items()}
        if not validar(valores, parent=janela_edicao, ignorar=indice):
            return
        if not preparar_anexos(valores, parent=janela_edicao):
            return
        if not tentar(gravar_edicao, {**cadastro, **valores}):
            return
        cadastro.update(valores)
        janela_edicao.destroy()
        atualizar_visualizacao()
        messagebox.showinfo("Sucesso", "Cadastro atualizado com sucesso!")

    frame_botoes_edicao = tk.Frame(janela_edicao)
    frame_botoes_edicao.grid(row=len(CAMPOS + CAMPOS_ANEXO), column=0, columnspan=2, pady=10)
    tk.Button(frame_botoes_edicao, text="Salvar", command=salvar).pack(side="left", padx=5)
    tk.Button(frame_botoes_edicao, text="Cancelar", command=janela_edicao.destroy).pack(side="left", padx=5)


def criar_tabela(pai):
    """Cria uma tabela (Treeview) com todas as colunas do cadastro e barras de rolagem."""
    moldura = tk.Frame(pai)
    moldura.pack(fill="both", expand=True)
    tabela = ttk.Treeview(moldura, columns=COLUNAS, show="headings", selectmode="extended")
    barra_v = ttk.Scrollbar(moldura, orient="vertical", command=tabela.yview)
    barra_h = ttk.Scrollbar(moldura, orient="horizontal", command=tabela.xview)
    tabela.configure(yscrollcommand=barra_v.set, xscrollcommand=barra_h.set)
    tabela.grid(row=0, column=0, sticky="nsew")
    barra_v.grid(row=0, column=1, sticky="ns")
    barra_h.grid(row=1, column=0, sticky="ew")
    moldura.rowconfigure(0, weight=1)
    moldura.columnconfigure(0, weight=1)
    for col in COLUNAS:
        tabela.heading(col, text=col)
        tabela.column(col, width=LARGURAS.get(col, 120), minwidth=50)
    return tabela


def botoes_de_arquivo(pai, tabela):
    """Botões para abrir o documento e o comprovante do cadastro selecionado."""
    tk.Button(pai, text="Abrir documento", command=lambda: abrir_anexo(tabela, "Documento")).pack(side="left", padx=5)
    tk.Button(pai, text="Abrir comprovante", command=lambda: abrir_anexo(tabela, "Comprovante")).pack(side="left", padx=5)


# ---------------------------------------------------------------------------
# Médicos, convênios e agenda
# ---------------------------------------------------------------------------

def normalizar_hora(texto):
    """'8:30', '08h30' ou '0830' viram '08:30'. Devolve None se não for uma hora válida."""
    t = texto.strip().lower().replace("h", ":").replace(".", ":")
    if re.fullmatch(r"\d{3,4}", t):
        t = t[:-2] + ":" + t[-2:]
    partes = t.split(":")
    if len(partes) == 1:
        partes.append("00")
    if len(partes) != 2 or not partes[0].isdigit() or not (partes[1].isdigit() or partes[1] == ""):
        return None
    hora, minuto = int(partes[0]), int(partes[1] or 0)
    if not (0 <= hora <= 23 and 0 <= minuto <= 59):
        return None
    return f"{hora:02d}:{minuto:02d}"


def ler_data(texto):
    """Converte 'DD/MM/AAAA' em date. Devolve None se for inválida."""
    try:
        return datetime.strptime(texto.strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def criar_lista(pai, colunas, altura):
    """Tabela simples (uma linha selecionável por vez) com barra de rolagem.
    'colunas' é uma lista de (nome, largura). 'pai' deve ser um quadro só para a tabela."""
    tabela = ttk.Treeview(pai, columns=[nome for nome, _ in colunas], show="headings",
                          selectmode="browse", height=altura)
    barra = ttk.Scrollbar(pai, orient="vertical", command=tabela.yview)
    tabela.configure(yscrollcommand=barra.set)
    tabela.pack(side="left", fill="both", expand=True)
    barra.pack(side="right", fill="y")
    for nome, largura in colunas:
        tabela.heading(nome, text=nome)
        tabela.column(nome, width=largura, minwidth=50)
    return tabela


def nova_janela(titulo):
    """Janela de diálogo que bloqueia a principal enquanto está aberta."""
    j = tk.Toplevel(janela)
    j.title(titulo)
    j.transient(janela)
    j.grab_set()
    j.resizable(False, False)
    return j


def linha_campo(pai, linha, rotulo, widget):
    tk.Label(pai, text=rotulo).grid(row=linha, column=0, sticky="e", padx=5, pady=3)
    widget.grid(row=linha, column=1, padx=5, pady=3, sticky="w")
    return widget


def botoes_dialogo(pai, linha, salvar, texto="Salvar"):
    quadro = tk.Frame(pai)
    quadro.grid(row=linha, column=0, columnspan=2, pady=10)
    tk.Button(quadro, text=texto, command=salvar).pack(side="left", padx=5)
    tk.Button(quadro, text="Cancelar", command=pai.destroy).pack(side="left", padx=5)


def medico_selecionado(avisar=True):
    """Devolve o médico escolhido na lista (dicionário) ou None."""
    selecionado = tree_medicos.selection()
    if not selecionado:
        if avisar:
            messagebox.showwarning("Selecione um médico", "Selecione um médico na lista.")
        return None
    return next((m for m in medicos if m["id"] == int(selecionado[0])), None)


def atualizar_medicos(selecionar_id=None):
    """Recarrega a lista de médicos do banco, mantendo (ou escolhendo) o médico selecionado."""
    if selecionar_id is None:
        atual = medico_selecionado(avisar=False)
        selecionar_id = atual["id"] if atual else None
    medicos[:] = carregar_medicos()
    for item in tree_medicos.get_children():
        tree_medicos.delete(item)
    for m in medicos:
        tree_medicos.insert("", "end", iid=str(m["id"]), values=(
            m["Nome"], m["CRM"], m["Especialidade"], ", ".join(m["Convênios"]) or "—"))
    if selecionar_id is not None and tree_medicos.exists(str(selecionar_id)):
        tree_medicos.selection_set(str(selecionar_id))
        tree_medicos.see(str(selecionar_id))
    atualizar_agenda()


def atualizar_agenda():
    """Mostra os convênios, os horários de atendimento e as consultas do médico selecionado."""
    for tabela in (tree_horarios, tree_consultas):
        for item in tabela.get_children():
            tabela.delete(item)
    medico = medico_selecionado(avisar=False)
    if not medico:
        lbl_agenda.config(text="Selecione um médico para ver a agenda.")
        return
    especialidade = f" ({medico['Especialidade']})" if medico["Especialidade"] else ""
    convenios = ", ".join(medico["Convênios"]) or "nenhum convênio cadastrado"
    lbl_agenda.config(text=f"Agenda de {medico['Nome']}{especialidade}   |   Convênios: {convenios}")
    for h in carregar_horarios(medico["id"]):
        tree_horarios.insert("", "end", iid=str(h["id"]),
                             values=(DIAS_SEMANA[h["dia_semana"]], h["inicio"], h["fim"]))
    for c in carregar_consultas(medico["id"], mostrar_passadas.get()):
        data = datetime.strptime(c["data"], "%Y-%m-%d").strftime("%d/%m/%Y")
        tree_consultas.insert("", "end", iid=str(c["id"]),
                              values=(data, c["hora"], c["nome"], c["obs"] or ""))


def dialogo_medico(medico=None):
    """Janela para cadastrar um médico novo ou editar o médico informado."""
    j = nova_janela("Editar médico" if medico else "Novo médico")
    e_nome = linha_campo(j, 0, "Nome:", tk.Entry(j, width=36))
    e_crm = linha_campo(j, 1, "CRM:", tk.Entry(j, width=36))
    e_esp = linha_campo(j, 2, "Especialidade:", tk.Entry(j, width=36))
    e_conv = linha_campo(j, 3, "Convênios que atende:", tk.Entry(j, width=36))
    dica = "Separe os convênios por vírgula."
    existentes = listar_convenios()
    if existentes:
        dica += "\nJá cadastrados: " + ", ".join(existentes)
    tk.Label(j, text=dica, fg="gray", justify="left", wraplength=320).grid(
        row=4, column=1, sticky="w", padx=5)
    if medico:
        e_nome.insert(0, medico["Nome"])
        e_crm.insert(0, medico["CRM"])
        e_esp.insert(0, medico["Especialidade"])
        e_conv.insert(0, ", ".join(medico["Convênios"]))

    def salvar():
        nome = e_nome.get().strip()
        if not nome:
            messagebox.showwarning("Campo obrigatório", "O nome do médico é obrigatório.", parent=j)
            return
        convenios = []
        for item in e_conv.get().split(","):
            item = item.strip()
            if item and item.lower() not in (c.lower() for c in convenios):
                convenios.append(item)
        dados = {"id": medico["id"] if medico else None, "Nome": nome, "CRM": e_crm.get().strip(),
                 "Especialidade": e_esp.get().strip(), "Convênios": convenios}
        if not tentar(gravar_medico, dados, msg_duplicado="Já existe um médico com este CRM."):
            return
        j.destroy()
        atualizar_medicos(dados["id"])

    botoes_dialogo(j, 5, salvar)


def editar_medico():
    medico = medico_selecionado()
    if medico:
        dialogo_medico(medico)


def excluir_medico():
    medico = medico_selecionado()
    if not medico:
        return
    qtd = con.execute("SELECT COUNT(*) FROM consultas WHERE medico_id = ?", (medico["id"],)).fetchone()[0]
    texto = f"Excluir {medico['Nome']}?\nOs horários de atendimento dele também serão apagados."
    if qtd:
        texto += f"\n{qtd} consulta(s) marcada(s) também serão apagadas."
    if messagebox.askyesno("Excluir médico", texto, icon="warning") and tentar(apagar_medico, medico["id"]):
        atualizar_medicos()


def dialogo_horario():
    """Adiciona um dia e horário de atendimento ao médico selecionado."""
    medico = medico_selecionado()
    if not medico:
        return
    j = nova_janela(f"Horário de atendimento - {medico['Nome']}")
    c_dia = linha_campo(j, 0, "Dia da semana:",
                        ttk.Combobox(j, values=DIAS_SEMANA, state="readonly", width=18))
    c_dia.current(0)
    e_inicio = linha_campo(j, 1, "Início (HH:MM):", tk.Entry(j, width=10))
    e_inicio.insert(0, "08:00")
    e_fim = linha_campo(j, 2, "Fim (HH:MM):", tk.Entry(j, width=10))
    e_fim.insert(0, "12:00")

    def salvar():
        inicio, fim = normalizar_hora(e_inicio.get()), normalizar_hora(e_fim.get())
        if not inicio or not fim:
            messagebox.showwarning("Hora inválida", "Digite as horas assim: 08:00", parent=j)
            return
        if fim <= inicio:
            messagebox.showwarning("Hora inválida", "O fim precisa ser depois do início.", parent=j)
            return
        dia = c_dia.current()
        for h in carregar_horarios(medico["id"]):
            if h["dia_semana"] == dia and inicio < h["fim"] and fim > h["inicio"]:
                messagebox.showwarning(
                    "Horário repetido",
                    f"Esse horário se sobrepõe a {DIAS_SEMANA[dia]} {h['inicio']}-{h['fim']}, que já está cadastrado.",
                    parent=j)
                return
        if tentar(gravar_horario, medico["id"], dia, inicio, fim):
            j.destroy()
            atualizar_agenda()

    botoes_dialogo(j, 3, salvar, "Adicionar")


def remover_horario():
    selecionado = tree_horarios.selection()
    if not selecionado:
        messagebox.showwarning("Nada selecionado", "Selecione um horário para remover.")
        return
    if messagebox.askyesno("Remover horário", "Remover este horário de atendimento?") \
            and tentar(apagar_horario, int(selecionado[0])):
        atualizar_agenda()


def dialogo_consulta():
    """Marca uma consulta do médico selecionado para um paciente do cadastro."""
    medico = medico_selecionado()
    if not medico:
        return
    pacientes = [c for c in cadastros if not c["Oculto"]]
    if not pacientes:
        messagebox.showwarning("Sem pacientes", "Cadastre um paciente na aba Cadastro antes de marcar uma consulta.")
        return
    j = nova_janela(f"Marcar consulta - {medico['Nome']}")
    rotulos = [f"{p['Nome']} - CPF {p['CPF']}" if p["CPF"] else p["Nome"] for p in pacientes]
    c_paciente = linha_campo(j, 0, "Paciente:", ttk.Combobox(j, values=rotulos, state="readonly", width=42))
    e_data = linha_campo(j, 1, "Data (DD/MM/AAAA):", tk.Entry(j, width=14))
    e_data.insert(0, date.today().strftime("%d/%m/%Y"))
    e_hora = linha_campo(j, 2, "Hora (HH:MM):", tk.Entry(j, width=10))
    e_obs = linha_campo(j, 3, "Observação:", tk.Entry(j, width=44))

    def salvar():
        if c_paciente.current() < 0:
            messagebox.showwarning("Campo obrigatório", "Escolha o paciente.", parent=j)
            return
        data = ler_data(e_data.get())
        if not data:
            messagebox.showwarning("Data inválida", "Digite a data assim: 25/12/2026", parent=j)
            return
        hora = normalizar_hora(e_hora.get())
        if not hora:
            messagebox.showwarning("Hora inválida", "Digite a hora assim: 14:30", parent=j)
            return
        if data < date.today():
            messagebox.showwarning("Data inválida", "Essa data já passou.", parent=j)
            return
        dia = data.weekday()
        atende = any(h["dia_semana"] == dia and h["inicio"] <= hora < h["fim"]
                     for h in carregar_horarios(medico["id"]))
        if not atende and not messagebox.askyesno(
                "Fora do horário de atendimento",
                f"{medico['Nome']} não atende {DIAS_SEMANA[dia].lower()} às {hora}.\nMarcar mesmo assim?",
                parent=j):
            return
        paciente = pacientes[c_paciente.current()]
        if tentar(gravar_consulta, medico["id"], paciente["id"], data.isoformat(), hora,
                  e_obs.get().strip(),
                  msg_duplicado="Esse médico já tem uma consulta marcada nesse dia e horário."):
            j.destroy()
            atualizar_agenda()

    botoes_dialogo(j, 4, salvar, "Marcar")


def cancelar_consulta():
    selecionado = tree_consultas.selection()
    if not selecionado:
        messagebox.showwarning("Nada selecionado", "Selecione uma consulta para cancelar.")
        return
    if messagebox.askyesno("Cancelar consulta", "Cancelar a consulta selecionada?") \
            and tentar(apagar_consulta, int(selecionado[0])):
        atualizar_agenda()


# ---------------------------------------------------------------------------
# Janela principal
# ---------------------------------------------------------------------------

janela = tk.Tk()
janela.title("Sistema de Cadastro com Abas")
janela.geometry("1000x600")

# Notebook (abas)
notebook = ttk.Notebook(janela)
notebook.pack(padx=10, pady=10, fill='both', expand=True)

# Aba de Cadastro
aba_cadastro = ttk.Frame(notebook)
notebook.add(aba_cadastro, text='Cadastro')

campos_cadastro = criar_campos(aba_cadastro)

# Botão cadastrar
btn_cadastrar = tk.Button(aba_cadastro, text="Cadastrar", command=cadastrar)
btn_cadastrar.grid(row=len(CAMPOS + CAMPOS_ANEXO), column=0, columnspan=2, pady=10)

# Aba de Visualização
aba_visualizar = ttk.Frame(notebook)
notebook.add(aba_visualizar, text='Visualizar Cadastros')

tree = criar_tabela(aba_visualizar)

frame_botoes = tk.Frame(aba_visualizar)
frame_botoes.pack(pady=8)
btn_editar = tk.Button(frame_botoes, text="Editar selecionado", command=lambda: editar_selecionado(tree))
btn_editar.pack(side="left", padx=5)
btn_ocultar = tk.Button(frame_botoes, text="Ocultar selecionado(s)", command=ocultar_selecionados)
btn_ocultar.pack(side="left", padx=5)
botoes_de_arquivo(frame_botoes, tree)

# Aba de Cadastros Ocultos
aba_ocultos = ttk.Frame(notebook)
notebook.add(aba_ocultos, text='Cadastros Ocultos (0)')

tree_ocultos = criar_tabela(aba_ocultos)

frame_botoes_ocultos = tk.Frame(aba_ocultos)
frame_botoes_ocultos.pack(pady=8)
btn_editar_oculto = tk.Button(frame_botoes_ocultos, text="Editar selecionado",
                              command=lambda: editar_selecionado(tree_ocultos))
btn_editar_oculto.pack(side="left", padx=5)
btn_restaurar = tk.Button(frame_botoes_ocultos, text="Restaurar selecionado(s)", command=restaurar_selecionados)
btn_restaurar.pack(side="left", padx=5)
botoes_de_arquivo(frame_botoes_ocultos, tree_ocultos)

# Aba de Médicos (cadastro de médicos, convênios que atendem e agenda)
aba_medicos = ttk.Frame(notebook)
notebook.add(aba_medicos, text='Médicos')
aba_medicos.columnconfigure(0, weight=1)
aba_medicos.rowconfigure(0, weight=1)
aba_medicos.rowconfigure(3, weight=2)
mostrar_passadas = tk.BooleanVar(value=False)

quadro_medicos = tk.Frame(aba_medicos)
quadro_medicos.grid(row=0, column=0, sticky="nsew", padx=5, pady=(5, 0))
tree_medicos = criar_lista(quadro_medicos, [("Nome", 230), ("CRM", 100), ("Especialidade", 180),
                                            ("Convênios", 380)], 5)
tree_medicos.bind("<<TreeviewSelect>>", lambda evento: atualizar_agenda())

frame_botoes_medicos = tk.Frame(aba_medicos)
frame_botoes_medicos.grid(row=1, column=0, pady=6)
tk.Button(frame_botoes_medicos, text="Novo médico", command=dialogo_medico).pack(side="left", padx=5)
tk.Button(frame_botoes_medicos, text="Editar médico", command=editar_medico).pack(side="left", padx=5)
tk.Button(frame_botoes_medicos, text="Excluir médico", command=excluir_medico).pack(side="left", padx=5)

lbl_agenda = tk.Label(aba_medicos, text="", anchor="w", fg="#1a4f8b")
lbl_agenda.grid(row=2, column=0, sticky="ew", padx=8, pady=(4, 0))

painel_agenda = tk.Frame(aba_medicos)
painel_agenda.grid(row=3, column=0, sticky="nsew", padx=5, pady=5)
painel_agenda.rowconfigure(0, weight=1)
painel_agenda.columnconfigure(0, weight=2)
painel_agenda.columnconfigure(1, weight=3)

# Horários de atendimento do médico selecionado
caixa_horarios = tk.LabelFrame(painel_agenda, text="Horários de atendimento")
caixa_horarios.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
lista_horarios = tk.Frame(caixa_horarios)
lista_horarios.pack(fill="both", expand=True, padx=5, pady=5)
tree_horarios = criar_lista(lista_horarios, [("Dia", 110), ("Início", 70), ("Fim", 70)], 6)
botoes_horarios = tk.Frame(caixa_horarios)
botoes_horarios.pack(pady=(0, 6))
tk.Button(botoes_horarios, text="Adicionar horário", command=dialogo_horario).pack(side="left", padx=5)
tk.Button(botoes_horarios, text="Remover horário", command=remover_horario).pack(side="left", padx=5)

# Consultas marcadas do médico selecionado
caixa_consultas = tk.LabelFrame(painel_agenda, text="Consultas marcadas")
caixa_consultas.grid(row=0, column=1, sticky="nsew")
lista_consultas = tk.Frame(caixa_consultas)
lista_consultas.pack(fill="both", expand=True, padx=5, pady=5)
tree_consultas = criar_lista(lista_consultas, [("Data", 90), ("Hora", 60), ("Paciente", 220),
                                               ("Observação", 200)], 6)
botoes_consultas = tk.Frame(caixa_consultas)
botoes_consultas.pack(pady=(0, 6))
tk.Button(botoes_consultas, text="Marcar consulta", command=dialogo_consulta).pack(side="left", padx=5)
tk.Button(botoes_consultas, text="Cancelar consulta", command=cancelar_consulta).pack(side="left", padx=5)
tk.Checkbutton(botoes_consultas, text="Mostrar consultas passadas", variable=mostrar_passadas,
               command=atualizar_agenda).pack(side="left", padx=5)

# Abre o banco de dados, carrega os cadastros e mostra nas tabelas
try:
    abrir_banco()
    cadastros.extend(carregar_cadastros())
    atualizar_medicos()
except sqlite3.Error as erro:
    messagebox.showerror("Erro no banco de dados", f"Não consegui abrir o banco de dados:\n{erro}")
    janela.destroy()
    sys.exit(1)
atualizar_visualizacao()


def fechar():
    con.close()
    janela.destroy()


janela.protocol("WM_DELETE_WINDOW", fechar)

janela.mainloop()
