"""Página de inicio pública."""
from typing import Any

import web

render = web.template.render('mvc/views/publico', base='template')


class Index:

    def GET(self) -> Any:
        return render.index()  # type: ignore[attr-defined]
