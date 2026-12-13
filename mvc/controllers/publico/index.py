"""Página de inicio pública."""
from typing import Any

import web
from mvc.controllers.publico.vista import render



class Index:

    def GET(self) -> Any:
        return render.index()  # type: ignore[attr-defined]
