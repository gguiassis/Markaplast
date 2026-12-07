import argparse

from app import models  # noqa: F401
from app.db.session import Base, SessionLocal, engine
from app.services.seed import seed_produtos
from app.services.seed_demo import restore_demo_data, seed_demo_data


def main() -> None:
    parser = argparse.ArgumentParser(description="Cria ou restaura a base fictícia de demonstração do Markaplast.")
    parser.add_argument("--reset", action="store_true", help="Restaura a base demo, recusando bancos com dados externos.")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_produtos(db)
        alterou = restore_demo_data(db) if args.reset else seed_demo_data(db)
        print("Base de demonstração restaurada." if args.reset and alterou else "Base de demonstração criada." if alterou else "Base de demonstração já está carregada.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
