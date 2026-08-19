
import pytest

from daedalus.cli.commands.skills import _write_skill_md
from daedalus.schema.app import DaedalusApp
from daedalus.schema.project import DaedalusProject
from daedalus.schema.skill import Skill


class TestSkillSchema:
    def test_valid_kebab_name(self):
        skill = Skill(name="loan-calculator", description="Calcula préstamos")
        assert skill.name == "loan-calculator"

    def test_snake_name_raises(self):
        with pytest.raises(ValueError, match="kebab-case"):
            Skill(name="loan_calculator", description="x")

    def test_invalid_name_raises(self):
        with pytest.raises(ValueError, match="kebab-case"):
            Skill(name="Loan Calculator", description="x")

    def test_consecutive_hyphens_raise(self):
        with pytest.raises(ValueError, match="kebab-case"):
            Skill(name="loan--calculator", description="x")

    def test_defaults(self):
        skill = Skill(name="budget-analyzer", description="Analiza presupuesto")
        assert skill.instructions == ""
        assert skill.license is None
        assert skill.allowed_tools is None


class TestWriteSkillMd:
    def test_writes_frontmatter_and_body(self, tmp_path):
        skill = Skill(
            name="loan-calculator",
            description="Calcula cuotas de préstamos",
            instructions="## Fórmula\ncuota = P * i / (1 - (1+i)^-n)",
        )
        skill_dir = _write_skill_md(skill, tmp_path)

        md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        assert "---" in md
        assert "name: loan-calculator" in md
        assert "description: Calcula cuotas de préstamos" in md
        assert "## Fórmula" in md
        assert "cuota = P * i" in md

    def test_directory_name_matches_skill_name(self, tmp_path):
        skill = Skill(name="area-chart", description="Genera gráficos")
        skill_dir = _write_skill_md(skill, tmp_path)
        assert skill_dir.name == "area-chart"


class TestProjectSkills:
    def test_add_and_get_skill(self):
        project = DaedalusProject(name="finanzas")
        project.add_skill_def(Skill(name="loan-calculator", description="x"))
        assert project.get_skill("loan-calculator") is not None
        assert project.get_skill("missing") is None

    def test_duplicate_raises(self):
        project = DaedalusProject(name="finanzas")
        project.add_skill_def(Skill(name="loan-calculator", description="x"))
        with pytest.raises(ValueError, match="ya existe"):
            project.add_skill_def(Skill(name="loan-calculator", description="y"))

    def test_remove_skill(self):
        project = DaedalusProject(name="finanzas")
        project.add_skill_def(Skill(name="loan-calculator", description="x"))
        assert project.remove_skill_def("loan-calculator") is True
        assert project.remove_skill_def("loan-calculator") is False


class TestAppSkillLinks:
    def test_link_and_unlink(self):
        app = DaedalusApp(name="test")
        app.link_skill("loan-calculator")
        assert app.skills == ["loan-calculator"]
        app.link_skill("loan-calculator")
        assert app.skills == ["loan-calculator"]
        assert app.unlink_skill("loan-calculator") is True
        assert app.unlink_skill("loan-calculator") is False

    def test_get_skill(self):
        app = DaedalusApp(name="test")
        assert app.get_skill("nope") is None
        app.link_skill("budget-analyzer")
        assert app.get_skill("budget-analyzer") == "budget-analyzer"
