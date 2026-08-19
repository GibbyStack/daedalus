from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class StateFieldType(str, Enum):
    STR = "str"
    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    DICT = "dict"
    LIST = "list"


class StateReducer(str, Enum):
    OVERWRITE = "overwrite"
    APPEND = "append"
    MERGE = "merge"


class StateField(BaseModel):
    name: str = Field(..., description="Nombre del campo en el estado del grafo")
    type: StateFieldType = Field(..., description="Tipo de dato del campo")
    reducer: StateReducer = Field(
        default=StateReducer.OVERWRITE,
        description="Comportamiento al escribir el campo: sobrescribir, añadir o mergear",
    )
    default: Any = Field(default=None, description="Valor por defecto del campo")
    description: str | None = Field(default=None, description="Descripción del campo")

    def to_adk_type(self) -> str:
        type_map = {
            StateFieldType.STR: "str",
            StateFieldType.INT: "int",
            StateFieldType.FLOAT: "float",
            StateFieldType.BOOL: "bool",
            StateFieldType.DICT: "dict",
            StateFieldType.LIST: "list",
        }
        return type_map[self.type]


class GraphState(BaseModel):
    messages_enabled: bool = Field(
        default=True,
        description="Incluye el campo 'messages' por defecto (List[BaseMessage])",
    )
    fields: list[StateField] = Field(
        default_factory=list,
        description="Campos adicionales definidos por el usuario en el estado del grafo",
    )

    def add_field(self, field: StateField) -> None:
        if any(f.name == field.name for f in self.fields):
            raise ValueError(f"El campo '{field.name}' ya existe en el estado")
        self.fields.append(field)

    def get_field(self, name: str) -> StateField | None:
        for field in self.fields:
            if field.name == name:
                return field
        return None

    def remove_field(self, name: str) -> bool:
        field = self.get_field(name)
        if field:
            self.fields.remove(field)
            return True
        return False

    def update_field(
        self,
        name: str,
        field_type: StateFieldType | None = None,
        reducer: StateReducer | None = None,
        default: Any = None,
    ) -> StateField | None:
        field = self.get_field(name)
        if field is None:
            return None
        if field_type is not None:
            field.type = field_type
        if reducer is not None:
            field.reducer = reducer
        if default is not None:
            field.default = default
        return field
