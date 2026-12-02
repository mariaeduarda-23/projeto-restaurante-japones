
import os
from functools import wraps
from io import BytesIO

from flask import (
    Flask, render_template, request, redirect,
    send_file, session, url_for
)

from werkzeug.security import generate_password_hash, check_password_hash

from banco import conectar, criar_tabelas, cadastrar_cardapio

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer
)


app = Flask(__name__)

# Chave usada para proteger as sessões
app.secret_key = os.getenv(
    "SECRET_KEY",
    "chave-temporaria-apenas-para-testes-locais"
)


# ==========================================
# CONTROLE DE ACESSO
# ==========================================

def login_obrigatorio(funcao):
    @wraps(funcao)
    def verificar(*args, **kwargs):
        if "usuario_id" not in session:
            return redirect(url_for("login"))
        return funcao(*args, **kwargs)
    return verificar


def funcionario_obrigatorio(funcao):
    @wraps(funcao)
    def verificar(*args, **kwargs):
        if "usuario_id" not in session:
            return redirect(url_for("login"))

        if session.get("usuario_tipo") != "funcionario":
            return "Acesso permitido somente para funcionários.", 403

        return funcao(*args, **kwargs)
    return verificar


# ==========================================
# INÍCIO
# ==========================================

@app.route("/")
def inicio():
    return render_template("index.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form["email"].strip().lower()
        senha = request.form["senha"]

        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            """
            SELECT id, nome, email, senha, tipo
            FROM usuarios
            WHERE email = %s
            """,
            (email,)
        )

        usuario = cursor.fetchone()

        cursor.close()
        conexao.close()

        if usuario and check_password_hash(usuario[3], senha):

            session["usuario_id"] = usuario[0]
            session["usuario_nome"] = usuario[1]
            session["usuario_tipo"] = usuario[4]

            return redirect(url_for("inicio"))

        return render_template(
            "login.html",
            erro="E-mail ou senha incorretos."
        )

    return render_template("login.html")


# ==========================================
# CADASTRO DE CLIENTES
# ==========================================

@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():

    if request.method == "POST":

        nome = request.form["nome"].strip()
        email = request.form["email"].strip().lower()
        senha = request.form["senha"]
        confirmar_senha = request.form["confirmar_senha"]

        if len(senha) < 8:
            return render_template(
                "cadastro.html",
                erro="A senha precisa ter pelo menos 8 caracteres."
            )

        if senha != confirmar_senha:
            return render_template(
                "cadastro.html",
                erro="As senhas não são iguais."
            )

        senha_hash = generate_password_hash(senha)

        conexao = conectar()
        cursor = conexao.cursor()

        try:
            cursor.execute(
                """
                INSERT INTO usuarios (nome, email, senha, tipo)
                VALUES (%s, %s, %s, %s)
                """,
                (nome, email, senha_hash, "cliente")
            )

            conexao.commit()

        except Exception:
            conexao.rollback()
            cursor.close()
            conexao.close()

            return render_template(
                "cadastro.html",
                erro="Não foi possível cadastrar. Verifique se esse e-mail já existe."
            )

        cursor.close()
        conexao.close()

        return redirect(url_for("login"))

    return render_template("cadastro.html")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ==========================================
# SOBRE
# ==========================================

@app.route("/sobre")
def sobre():
    return render_template("sobre.html")


# ==========================================
# CARDÁPIO PARA CLIENTES
# ==========================================

@app.route("/cardapio")
@login_obrigatorio
def cardapio():

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM produtos")
    lista_produtos = cursor.fetchall()

    cursor.close()
    conexao.close()

    return render_template(
        "cardapio.html",
        produtos=lista_produtos
    )


# ==========================================
# CLIENTES - ÁREA DO FUNCIONÁRIO
# ==========================================

@app.route("/clientes")
@funcionario_obrigatorio
def clientes():

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM clientes")
    lista_clientes = cursor.fetchall()

    cursor.close()
    conexao.close()

    return render_template(
        "clientes.html",
        clientes=lista_clientes
    )


@app.route("/cadastrar_cliente", methods=["GET", "POST"])
@funcionario_obrigatorio
def cadastrar_cliente():

    if request.method == "POST":

        nome = request.form["nome"]
        telefone = request.form["telefone"]

        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            "INSERT INTO clientes (nome, telefone) VALUES (%s, %s)",
            (nome, telefone)
        )

        conexao.commit()
        cursor.close()
        conexao.close()

        return redirect(url_for("clientes"))

    return render_template("cadastrar_cliente.html")


@app.route("/editar_cliente/<int:id>", methods=["GET", "POST"])
@funcionario_obrigatorio
def editar_cliente(id):

    conexao = conectar()
    cursor = conexao.cursor()

    if request.method == "POST":

        nome = request.form["nome"]
        telefone = request.form["telefone"]

        cursor.execute(
            """
            UPDATE clientes
            SET nome = %s, telefone = %s
            WHERE id = %s
            """,
            (nome, telefone, id)
        )

        conexao.commit()
        cursor.close()
        conexao.close()

        return redirect(url_for("clientes"))

    cursor.execute(
        "SELECT * FROM clientes WHERE id = %s",
        (id,)
    )

    cliente = cursor.fetchone()

    cursor.close()
    conexao.close()

    return render_template(
        "editar_cliente.html",
        cliente=cliente
    )


@app.route("/excluir_cliente/<int:id>")
@funcionario_obrigatorio
def excluir_cliente_web(id):

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "DELETE FROM clientes WHERE id = %s",
        (id,)
    )

    conexao.commit()
    cursor.close()
    conexao.close()

    return redirect(url_for("clientes"))


# ==========================================
# PRODUTOS - ÁREA DO FUNCIONÁRIO
# ==========================================

@app.route("/produtos")
@funcionario_obrigatorio
def produtos():

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM produtos")
    lista_produtos = cursor.fetchall()

    cursor.close()
    conexao.close()

    return render_template(
        "produtos.html",
        produtos=lista_produtos
    )


@app.route("/cadastrar_produto", methods=["GET", "POST"])
@funcionario_obrigatorio
def cadastrar_produto():

    if request.method == "POST":

        nome = request.form["nome"]
        categoria = request.form["categoria"]
        preco = float(request.form["preco"])

        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            """
            INSERT INTO produtos (nome, categoria, preco)
            VALUES (%s, %s, %s)
            """,
            (nome, categoria, preco)
        )

        conexao.commit()
        cursor.close()
        conexao.close()

        return redirect(url_for("produtos"))

    return render_template("cadastrar_produto.html")


@app.route("/editar_produto/<int:id>", methods=["GET", "POST"])
@funcionario_obrigatorio
def editar_produto(id):

    conexao = conectar()
    cursor = conexao.cursor()

    if request.method == "POST":

        nome = request.form["nome"]
        categoria = request.form["categoria"]
        preco = float(request.form["preco"])

        cursor.execute(
            """
            UPDATE produtos
            SET nome = %s, categoria = %s, preco = %s
            WHERE id = %s
            """,
            (nome, categoria, preco, id)
        )

        conexao.commit()
        cursor.close()
        conexao.close()

        return redirect(url_for("produtos"))

    cursor.execute(
        "SELECT * FROM produtos WHERE id = %s",
        (id,)
    )

    produto = cursor.fetchone()

    cursor.close()
    conexao.close()

    return render_template(
        "editar_produto.html",
        produto=produto
    )


@app.route("/excluir_produto/<int:id>")
@funcionario_obrigatorio
def excluir_produto_web(id):

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "DELETE FROM produtos WHERE id = %s",
        (id,)
    )

    conexao.commit()
    cursor.close()
    conexao.close()

    return redirect(url_for("produtos"))


# ==========================================
# EXPORTAR CARDÁPIO EM PDF
# ==========================================

@app.route("/exportar_produtos_pdf")
@login_obrigatorio
def exportar_produtos_pdf():

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM produtos")
    produtos = cursor.fetchall()

    cursor.close()
    conexao.close()

    arquivo = BytesIO()

    documento = SimpleDocTemplate(
        arquivo,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    estilos = getSampleStyleSheet()

    titulo = ParagraphStyle(
        "TituloJapones",
        parent=estilos["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#a4701f"),
        fontSize=20
    )

    elementos = []

    elementos.append(
        Paragraph("和 Restaurante Japonês", titulo)
    )

    elementos.append(Spacer(1, 10))

    elementos.append(
        Paragraph("Cardápio do Restaurante", estilos["Heading2"])
    )

    elementos.append(Spacer(1, 20))

    dados = [
        ["Produto", "Categoria", "Preço"]
    ]

    for produto in produtos:
        dados.append([
            str(produto[1]),
            str(produto[2]),
            "R$ {:.2f}".format(float(produto[3])).replace(".", ",")
        ])

    tabela = Table(
        dados,
        colWidths=[190, 160, 100]
    )

    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#a4701f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#f5eee7")
        ]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10)
    ]))

    elementos.append(tabela)

    documento.build(elementos)

    arquivo.seek(0)

    return send_file(
        arquivo,
        as_attachment=True,
        download_name="cardapio_restaurante.pdf",
        mimetype="application/pdf"
    )


# ==========================================
# PEDIDOS - ÁREA DO FUNCIONÁRIO
# ==========================================

@app.route("/pedidos")
@funcionario_obrigatorio
def pedidos():

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("""
        SELECT
            pedidos.id,
            clientes.nome,
            produtos.nome,
            pedidos.quantidade,
            produtos.preco
        FROM pedidos
        JOIN clientes
        ON pedidos.cliente_id = clientes.id
        JOIN produtos
        ON pedidos.produto_id = produtos.id
    """)

    lista_pedidos = cursor.fetchall()

    cursor.close()
    conexao.close()

    return render_template(
        "pedidos.html",
        pedidos=lista_pedidos
    )


@app.route("/cadastrar_pedido", methods=["GET", "POST"])
@funcionario_obrigatorio
def cadastrar_pedido():

    conexao = conectar()
    cursor = conexao.cursor()

    if request.method == "POST":

        cliente_id = int(request.form["cliente_id"])
        produto_id = int(request.form["produto_id"])
        quantidade = int(request.form["quantidade"])

        if quantidade <= 0:
            cursor.close()
            conexao.close()
            return "Quantidade inválida!"

        cursor.execute(
            """
            INSERT INTO pedidos (cliente_id, produto_id, quantidade)
            VALUES (%s, %s, %s)
            """,
            (cliente_id, produto_id, quantidade)
        )

        conexao.commit()
        cursor.close()
        conexao.close()

        return redirect(url_for("pedidos"))

    cursor.execute("SELECT * FROM clientes")
    lista_clientes = cursor.fetchall()

    cursor.execute("SELECT * FROM produtos")
    lista_produtos = cursor.fetchall()

    cursor.close()
    conexao.close()

    return render_template(
        "cadastrar_pedido.html",
        clientes=lista_clientes,
        produtos=lista_produtos
    )


@app.route("/editar_pedido/<int:id>", methods=["GET", "POST"])
@funcionario_obrigatorio
def editar_pedido(id):

    conexao = conectar()
    cursor = conexao.cursor()

    if request.method == "POST":

        cliente_id = int(request.form["cliente_id"])
        produto_id = int(request.form["produto_id"])
        quantidade = int(request.form["quantidade"])

        if quantidade <= 0:
            cursor.close()
            conexao.close()
            return "Quantidade inválida!"

        cursor.execute(
            """
            UPDATE pedidos
            SET cliente_id = %s, produto_id = %s, quantidade = %s
            WHERE id = %s
            """,
            (cliente_id, produto_id, quantidade, id)
        )

        conexao.commit()
        cursor.close()
        conexao.close()

        return redirect(url_for("pedidos"))

    cursor.execute(
        "SELECT * FROM pedidos WHERE id = %s",
        (id,)
    )

    pedido = cursor.fetchone()

    cursor.execute("SELECT * FROM clientes")
    lista_clientes = cursor.fetchall()

    cursor.execute("SELECT * FROM produtos")
    lista_produtos = cursor.fetchall()

    cursor.close()
    conexao.close()

    return render_template(
        "editar_pedido.html",
        pedido=pedido,
        clientes=lista_clientes,
        produtos=lista_produtos
    )


@app.route("/excluir_pedido/<int:id>")
@funcionario_obrigatorio
def excluir_pedido_web(id):

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "DELETE FROM pedidos WHERE id = %s",
        (id,)
    )

    conexao.commit()
    cursor.close()
    conexao.close()

    return redirect(url_for("pedidos"))


if __name__ == "__main__":
    app.run(debug=True)
