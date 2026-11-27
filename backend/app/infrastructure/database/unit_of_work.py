"""Adaptador SQLAlchemy del puerto ``UnitOfWork`` (DT5, Req 41.3)."""

from sqlalchemy.orm import Session


class SqlAlchemyUnitOfWork:
    """Confirma o envía los cambios de la sesión de la solicitud en curso."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        """Confirma la transacción; la llama el Caso_de_Uso de escritura (DT5)."""
        self._session.commit()

    def flush(self) -> None:
        """Envía los cambios pendientes sin confirmarlos."""
        self._session.flush()
