"""Testes do classificador. Rode: pytest tests/"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.classification import classify  # noqa: E402


class TestCritico:
    def test_nao_sabia_com_acento(self):
        assert classify("Eu não sabia disso").status == "CRITICO"

    def test_nao_sabia_sem_acento(self):
        assert classify("nao sabia que existia").status == "CRITICO"

    def test_travou(self):
        assert classify("o sistema travou ontem").status == "CRITICO"

    def test_sem_acesso(self):
        assert classify("Estou sem acesso ao painel").status == "CRITICO"

    def test_derrubar_as_contas(self):
        assert classify("isso pode derrubar as contas").status == "CRITICO"

    def test_case_insensitive(self):
        assert classify("FALHA grave aqui").status == "CRITICO"


class TestConfuso:
    def test_telefone_sem_fio(self):
        assert classify("foi tipo telefone sem fio").status == "CONFUSO"

    def test_falta_de_contexto(self):
        assert classify("teve falta de contexto").status == "CONFUSO"

    def test_pela_metade(self):
        assert classify("recebi a info pela metade").status == "CONFUSO"

    def test_terceiros(self):
        assert classify("soube por terceiros").status == "CONFUSO"


class TestClaro:
    def test_resposta_neutra(self):
        assert classify("Tudo certo, recebi a info diretamente.").status == "CLARO"

    def test_vazio(self):
        assert classify("").status == "CLARO"

    def test_whitespace(self):
        assert classify("    ").status == "CLARO"


class TestPrecedence:
    def test_critico_tem_prioridade_sobre_confuso(self):
        # "falha" (crítico) + "terceiros" (confuso) → ganha crítico
        result = classify("Falha por culpa de terceiros")
        assert result.status == "CRITICO"
        assert "falha" in result.matched_keywords


class TestMatchedKeywords:
    def test_retorna_keyword_que_casou(self):
        result = classify("Eu não sabia, e o sistema travou")
        assert result.status == "CRITICO"
        assert len(result.matched_keywords) >= 2
