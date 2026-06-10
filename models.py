from sqlalchemy import Column, Integer, String, Text
from database import Base
from datetime import datetime

class Funcionario(Base):
    __tablename__ = "funcionarios"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100))
    cargo = Column(String(100))
    departamento = Column(String(100))
    empresa = Column(String(100))
    dominio = Column(String(100))
    ferramentas = Column(String(255))
    resultado = Column(Text)
    data_cadastro = Column(String(50), default=lambda: datetime.now().strftime("%d/%m/%Y"))

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True)
    email = Column(String(100), unique=True, index=True)
    password_hash = Column(String(255))

class Equipe(Base):
    __tablename__ = "equipes"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), unique=True, index=True)
    sigla = Column(String(10), unique=True)
    lider = Column(String(100))
    cor = Column(String(50))