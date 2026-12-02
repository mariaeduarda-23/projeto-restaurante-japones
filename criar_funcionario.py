

from werkzeug.security import generate_password_hash
from banco import conectar


print("=== CADASTRO DE FUNCIONÁRIO ===")

nome = input("Nome do funcionário: ").strip()
email = input("E-mail do funcionário: ").strip().lower()
senha = input("Crie uma senha (mínimo 8 caracteres): ")

if not nome or not email:
    print("Nome e e-mail são obrigatórios.")

elif len(senha) < 8:
    print("A senha precisa ter pelo menos 8 caracteres.")

else:
    senha_hash = generate_password_hash(senha)

    conexao = conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO usuarios (nome, email, senha, tipo)
            VALUES (%s, %s, %s, %s)
            """,
            (nome, email, senha_hash, "funcionario")
        )

        conexao.commit()

        print("\nFuncionário cadastrado com sucesso!")

    except Exception as erro:
        conexao.rollback()
        print("\nNão foi possível cadastrar.")
        print("Verifique se esse e-mail já está cadastrado.")

    finally:
        cursor.close()
        conexao.close()
