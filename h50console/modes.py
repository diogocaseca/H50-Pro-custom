"""Modos da limpeza em andamento: os da etapa da rotina (2/40) ou, fora de rotina, as configurações gerais."""
from __future__ import annotations
from . import catalog, decoders

# campo do user_data da rotina (2/40) -> propriedade de configuração com a mesma escala (conferido em 09/12/2026)
ROUTINE_FIELDS = {"mop": "2/4", "fan": "2/9", "water": "2/10", "times": "2/8", "route": "2/74"}
_USER_DATA = {"mop": "mop", "fan": "fan", "water": "water", "times": "clean_count", "route": "clean_path"}
VACUUM, MOP = {1, 3, 4}, {2, 3, 4}          # valores do 2/4 que aspiram / que passam pano


def _int(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def current(snap: dict, room_names: dict[int, str] | None = None) -> dict | None:
    """Modos em uso enquanto o robô está ativo; None fora de limpeza.

    {"source": "routine"|"settings", "routine", "rooms", "zones", "mop", "fan", "water", "times", "route",
     "labels": {campo: texto}, "text"}"""
    if snap.get("2/2") not in catalog.ACTIVE_STATUS:
        return None
    names = room_names or {}
    custom = decoders.running_custom(snap.get("2/40"))
    out: dict = {"source": "settings", "routine": None, "rooms": None, "zones": None}
    if custom:
        out.update(source="routine", routine=custom["name"],
                   rooms=[names.get(i, str(i)) for i in custom["rooms"]] or None,
                   zones=len(custom["zones"]) or None)
        values = {f: _int(custom["params"].get(_USER_DATA[f])) for f in ROUTINE_FIELDS}
    else:
        rooms = decoders.current_config(snap.get("2/40")).get("rooms") or []
        out["rooms"] = [names.get(i, str(i)) for i in rooms] or None
        values = {f: _int(snap.get(p)) for f, p in ROUTINE_FIELDS.items()}
    out.update(values)
    labels = {f: catalog.label(p, values[f]) for f, p in ROUTINE_FIELDS.items() if values[f] is not None}
    out["labels"] = labels
    out["text"] = text(values, labels)
    return out


def text(values: dict, labels: dict) -> str:
    """Resumo curto: tipo · sucção (se aspira) · água (se passa pano) · passadas (se > 1) · rota (se não for a padrão)."""
    mop = values.get("mop")
    parts = [labels["mop"]] if "mop" in labels else []
    if "fan" in labels and (mop is None or mop in VACUUM):
        parts.append(f"Sucção: {labels['fan']}")
    if "water" in labels and (mop is None or mop in MOP):
        parts.append(f"Água: {labels['water']}")
    if "times" in labels and (values.get("times") or 1) > 1:
        parts.append(labels["times"])
    if "route" in labels and values.get("route") != 2:
        parts.append(f"Rota: {labels['route']}")
    return " · ".join(parts) or "—"
