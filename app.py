
from flask import Flask, render_template, request, redirect, send_file
from banco import conectar, criar_tabelas, cadastrar_cardapio

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer


app = Flask(__name__)


@app.route("/")
def inicio():
    return render_template("index.html")


# CLIENTES

@app.route("/clientes")
def clientes():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM clientes")
    lista_clientes = cursor.fetchall()

    conexao.close()

    return render_template("clientes.html", clientes=lista_clientes)


@app.route("/cadastrar_cliente", methods=["GET", "POST"])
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
        conexao.close()

        return redirect("/clientes")

    return render_template("cadastrar_cliente.html")


@app.route("/editar_cliente/<int:id>", methods=["GET", "POST"])
def editar_cliente(id):
    conexao = conectar()
    cursor = conexao.cursor()

    if request.method == "POST":
        nome = request.form["nome"]
        telefone = request.form["telefone"]

        cursor.execute(
            "UPDATE clientes SET nome = %s, telefone = %s WHERE id = %s",
            (nome, telefone, id)
        )

        conexao.commit()
        conexao.close()

        return redirect("/clientes")

    cursor.execute("SELECT * FROM clientes WHERE id = %s", (id,))
    cliente = cursor.fetchone()

    conexao.close()

    return render_template("editar_cliente.html", cliente=cliente)


@app.route("/excluir_cliente/<int:id>")
def excluir_cliente_web(id):
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("DELETE FROM clientes WHERE id = %s", (id,))

    conexao.commit()
    conexao.close()

    return redirect("/clientes")


# PRODUTOS

@app.route("/produtos")
def produtos():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM produtos")
    lista_produtos = cursor.fetchall()

    conexao.close()

    return render_template("produtos.html", produtos=lista_produtos)


# EXPORTAR PRODUTOS EM PDF

@app.route("/exportar_produtos_pdf")
def exportar_produtos_pdf():

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM produtos")
    produtos = cursor.fetchall()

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

    elementos.append(Paragraph("Restaurante Japones", titulo))
    elementos.append(Spacer(1, 10))

    elementos.append(
        Paragraph("Relatorio de Produtos Cadastrados", estilos["Heading2"])
    )

    elementos.append(Spacer(1, 20))

    dados = [
        ["ID", "Produto", "Categoria", "Preco"]
    ]

    for produto in produtos:
        dados.append([
            str(produto[0]),
            str(produto[1]),
            str(produto[2]),
            "R$ {:.2f}".format(float(produto[3])).replace(".", ",")
        ])

    tabela = Table(
        dados,
        colWidths=[45, 180, 150, 100]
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
        download_name="produtos_restaurante.pdf",
        mimetype="application/pdf"
    )


@app.route("/cadastrar_produto", methods=["GET", "POST"])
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
        conexao.close()

        return redirect("/produtos")

    return render_template("cadastrar_produto.html")


@app.route("/editar_produto/<int:id>", methods=["GET", "POST"])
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
        conexao.close()

        return redirect("/produtos")

    cursor.execute("SELECT * FROM produtos WHERE id = %s", (id,))
    produto = cursor.fetchone()

    conexao.close()

    return render_template("editar_produto.html", produto=produto)


@app.route("/excluir_produto/<int:id>")
def excluir_produto_web(id):
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("DELETE FROM produtos WHERE id = %s", (id,))

    conexao.commit()
    conexao.close()

    return redirect("/produtos")


# PEDIDOS

@app.route("/pedidos")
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

    conexao.close()

    return render_template("pedidos.html", pedidos=lista_pedidos)


@app.route("/cadastrar_pedido", methods=["GET", "POST"])
def cadastrar_pedido():
    conexao = conectar()
    cursor = conexao.cursor()

    if request.method == "POST":
        cliente_id = int(request.form["cliente_id"])
        produto_id = int(request.form["produto_id"])
        quantidade = int(request.form["quantidade"])

        if quantidade <= 0:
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
        conexao.close()

        return redirect("/pedidos")

    cursor.execute("SELECT * FROM clientes")
    lista_clientes = cursor.fetchall()

    cursor.execute("SELECT * FROM produtos")
    lista_produtos = cursor.fetchall()

    conexao.close()

    return render_template(
        "cadastrar_pedido.html",
        clientes=lista_clientes,
        produtos=lista_produtos
    )


@app.route("/editar_pedido/<int:id>", methods=["GET", "POST"])
def editar_pedido(id):
    conexao = conectar()
    cursor = conexao.cursor()

    if request.method == "POST":
        cliente_id = int(request.form["cliente_id"])
        produto_id = int(request.form["produto_id"])
        quantidade = int(request.form["quantidade"])

        if quantidade <= 0:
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
        conexao.close()

        return redirect("/pedidos")

    cursor.execute("SELECT * FROM pedidos WHERE id = %s", (id,))
    pedido = cursor.fetchone()

    cursor.execute("SELECT * FROM clientes")
    lista_clientes = cursor.fetchall()

    cursor.execute("SELECT * FROM produtos")
    lista_produtos = cursor.fetchall()

    conexao.close()

    return render_template(
        "editar_pedido.html",
        pedido=pedido,
        clientes=lista_clientes,
        produtos=lista_produtos
    )


@app.route("/excluir_pedido/<int:id>")
def excluir_pedido_web(id):
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("DELETE FROM pedidos WHERE id = %s", (id,))

    conexao.commit()
    conexao.close()

    return redirect("/pedidos")


if __name__ == "__main__":
    app.run(debug=True)
