# Placa de mármol en un muro de la Plaza de los Aljibes, con el texto real (1812).
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from common import box, mat, R
import kit

TEXT = ("A LA MEMORIA\nDEL CABO DE INVALIDOS\nJOSE GARCIA\nQUE CON RIESGO DE PERDER LA VIDA\n"
        "SALVO DE LA RUINA\nLOS ALCAZARES Y TORRES\nDE LA ALHAMBRA\nEN MDCCCXII.\nEL CUERPO DE INVALIDOS")
PLACA = Vector((0, 0, 2.2))  # centre of the plaque face; the wall runs along X, facing -Y


def build(at=PLACA):
    wall = mat("aljibes_wall", (.78, .45, .3), .85)
    kit.blocks("Aljibes_wall", [((at.x, at.y + .6, 3), (14, 1.0, 6))], wall)
    kit.blocks("Aljibes_coping", [((at.x, at.y + .55, 6.1), (14.4, 1.2, .3))], mat("aljibes_stone", (.82, .72, .58), .8))
    kit.blocks("Aljibes_floor", [((at.x, at.y - 6, -.05), (20, 14, .1))], mat("aljibes_cobble", (.66, .6, .52), .9))
    marble = mat("placa_marble", (.93, .92, .88), .25)
    frame = mat("placa_frame_stone", (.6, .55, .48), .6)
    box("Placa_frame", (2.5, .14, 1.9), (at.x, at.y + .07, at.z), frame, bevel=.04)
    box("Placa", (2.3, .12, 1.7), (at.x, at.y, at.z), marble, bevel=.02)
    cu = bpy.data.curves.new("Placa_text", "FONT")
    cu.body = TEXT
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.size, cu.space_line, cu.extrude = .145, 1.05, .004
    t = bpy.data.objects.new("Placa_text", cu)
    t.location = (at.x, at.y - .065, at.z)
    t.rotation_euler = (R(90), 0, 0)
    bpy.context.scene.collection.objects.link(t)
    t.data.materials.append(mat("placa_letters", (.12, .1, .08), .5))
    return t


if __name__ == "__main__":
    kit.scene_setup(1)
    kit.sky("day")
    build()
    kit.cam("Cam", (0, -3.2, 2.2), (0, 0, 2.2), 50)
    kit.still(os.path.join(kit.out_dir("tests"), "placa.png"), 1)
