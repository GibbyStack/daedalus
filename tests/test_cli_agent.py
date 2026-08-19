
from daedalus.cli.commands.agent import _resolve_prompt


class TestResolvePrompt:
    def test_long_prompt_is_not_treated_as_file(self):
        prompt = "Analizas los datos financieros extraídos que recibes del paso anterior. " * 10
        assert len(prompt) > 255
        resolved, source = _resolve_prompt(prompt)
        assert resolved == prompt
        assert source is False

    def test_inline_prompt_with_spaces(self):
        prompt = "Eres un asistente financiero personal."
        resolved, source = _resolve_prompt(prompt)
        assert resolved == prompt
        assert source is False

    def test_existing_txt_file_is_loaded(self, tmp_path):
        prompt_file = tmp_path / "prompt.txt"
        prompt_file.write_text("Contenido del archivo", encoding="utf-8")
        resolved, source = _resolve_prompt(str(prompt_file))
        assert resolved == "Contenido del archivo"
        assert source is True

    def test_nonexistent_txt_file_returns_prompt(self):
        prompt = "/tmp/no_existe_este_archivo.txt"
        resolved, source = _resolve_prompt(prompt)
        assert resolved == prompt
        assert source is False

    def test_plain_text_without_extension(self, tmp_path):
        plain = tmp_path / "notas"
        plain.write_text("contenido", encoding="utf-8")
        resolved, source = _resolve_prompt(str(plain))
        assert resolved == str(plain)
        assert source is False
