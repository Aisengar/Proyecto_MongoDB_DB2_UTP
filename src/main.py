import sys
from services.cine_service import CineService
from gui.app import App


def main():
    db = "cine_prueba_db" if "--prueba" in sys.argv else "cine_db"
    App(CineService(db)).mainloop()


if __name__ == "__main__":
    main()