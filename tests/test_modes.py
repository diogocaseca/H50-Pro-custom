import json
import unittest

from h50console import decoders, modes

# 2/40 da rotina "Limp manhã pano fund" em 09/12/2026: duas etapas com modos diferentes
NAMES = ["mode", "mop", "fan", "water", "clean_count", "more", "ai", "clean_path", "mode_data"]


def stage(values, name="Limp manhã pano fund"):
    return json.dumps({"user_define": {"id": 1790770838, "v": 1, "name": name, "user_data": [NAMES, values]},
                       "clean_mode": 7, "is_ai_cleaning": False, "dirty_cleaning": False})


ROOMS = {3: "Sala", 4: "Quarto", 5: "Escritório", 6: "Fundos", 7: "Cozinha"}
SETTINGS = {"2/4": 3, "2/9": 2, "2/10": 1, "2/8": 1, "2/74": 2}


class ModesTest(unittest.TestCase):
    def test_routine_room_stage(self):
        custom = decoders.running_custom(stage([3, 1, 3, 2, 1, 0, 0, 2, [4, 3, 5]]))
        self.assertEqual((custom["rooms"], custom["zones"]), ([4, 3, 5], []))
        m = modes.current({"2/2": 4, "2/40": stage([3, 1, 3, 2, 1, 0, 0, 2, [4, 3, 5]]), **SETTINGS}, ROOMS)
        self.assertEqual((m["source"], m["routine"], m["rooms"], m["zones"]),
                         ("routine", "Limp manhã pano fund", ["Quarto", "Sala", "Escritório"], None))
        self.assertEqual(m["text"], "Aspirando · Sucção: Intenso")     # só aspira: água não entra
        m = modes.current({"2/2": 12, "2/40": stage([3, 3, 3, 2, 1, 0, 0, 2, [6, 7]]), **SETTINGS}, ROOMS)
        self.assertEqual(m["rooms"], ["Fundos", "Cozinha"])                # já na base preparando a 2ª etapa
        self.assertEqual(m["text"], "Aspirando e esfregando · Sucção: Intenso · Água: Nível 2")

    def test_routine_zone_stage(self):
        z = [147, -464, 147, -1921, 2924, -1921, 2924, -464]
        m = modes.current({"2/2": 4, "2/40": stage([2, 2, 1, 3, 2, 0, 0, 3, [z]], "Frente sofá")}, ROOMS)
        self.assertEqual((m["rooms"], m["zones"]), (None, 1))
        self.assertEqual(m["text"], "Esfregando · Água: Nível 3 · Duas vezes · Rota: Profunda")

    def test_settings_outside_routine(self):
        m = modes.current({"2/2": 4, "2/40": '{"rooms":[7],"clean_mode":3}', **SETTINGS}, ROOMS)
        self.assertEqual((m["source"], m["routine"], m["rooms"]), ("settings", None, ["Cozinha"]))
        self.assertEqual(m["text"], "Aspirando e esfregando · Sucção: Padrão · Água: Nível 1")
        self.assertEqual(m["labels"]["times"], "Uma vez")

    def test_idle_and_missing(self):
        self.assertIsNone(modes.current({"2/2": 9, **SETTINGS}))           # na base, carregando
        self.assertIsNone(modes.current({}))
        self.assertEqual(modes.current({"2/2": 4})["text"], "—")           # configurações ainda não lidas


if __name__ == "__main__":
    unittest.main()
