"""Hand-traced photo observations (pixel coordinates in the ORIGINAL product
images, read off 3x gridded zoom crops in form_study/out/crops). Each entry:
feature name -> list of (x, y) with a sigma in px. 'pt' features are single
3D points; 'curve' features are samples along a 3D curve (point-to-curve).
The upholstery bottom edges in P1 were traced automatically (red -> black
transition per column, see trace_bottom())."""
import numpy as np
from common import load

OBS = {
    'P1': {
        'G1': ('pt', [(197, 813)], 3),
        'G2': ('pt', [(484, 826)], 3),
        'G5': ('pt', [(1226, 750)], 3),
        'bc_back_top': ('pt', [(892, 462)], 3),
        'ab_back_top': ('pt', [(491, 478)], 4),
        'bc_seatback': ('pt', [(878, 568)], 5),
        'bc_welt': ('pt', [(856, 622)], 5),
        'c_welt': ('curve', [(940, 627), (1000, 628), (1100, 629), (1195, 630)], 4),
        'b_welt': ('curve', [(653, 640), (750, 633), (845, 623)], 5),
        'c_arm_crease_out': ('pt', [(1285, 640)], 8),
        'c_arm_top_front': ('pt', [(1262, 500)], 8),
        'c_welt_end': ('pt', [(1205, 632)], 4),
        'c_seatback': ('curve', [(950, 563), (1050, 565), (1150, 568)], 4),
        'c_back_top': ('curve', [(900, 462), (940, 463), (1180, 470), (1235, 472)], 4),
        'b_back_top': ('curve', [(500, 477), (550, 475), (770, 466), (880, 463)], 4),
        'b_seatback': ('curve', [(780, 564), (840, 566)], 6),
        'chaise_welt': ('curve', [(250, 703), (350, 702), (450, 700), (550, 697), (620, 693)], 6),
    },
    'P2': {
        'G1': ('pt', [(523, 907)], 3),
        'G2': ('pt', [(1020, 866)], 3),
        'bc_back_top': ('pt', [(895, 256)], 4),
        'bc_welt': ('pt', [(1110, 494)], 3),
        'c_welt': ('curve', [(1150, 491), (1200, 488), (1270, 483)], 4),
        'b_welt': ('curve', [(1010, 527), (1050, 512), (1100, 497)], 5),
        'chaise_side': ('curve', [(600, 497), (700, 494), (800, 500), (900, 510)], 6),
        'ring_crease': ('curve', [(125, 630), (260, 660), (380, 685)], 6),
        'ring_welt': ('curve', [(130, 415), (330, 427), (465, 437)], 6),
        'chaise_welt': ('curve', [(790, 670), (865, 667), (940, 662), (1015, 657)], 6),
        'ring_end_top': ('pt', [(474, 441)], 8),
        'ring_end_crease': ('pt', [(398, 690)], 8),
    },
    'P3': {
        'bc_welt': ('pt', [(800, 182)], 6),
        'bc_seatback': ('pt', [(482, 96)], 6),
        'bc_seamtop': ('curve', [(520, 104), (600, 118), (700, 140), (770, 168)], 6),
        'c_welt': ('curve', [(850, 159), (950, 116), (1050, 73)], 5),
        'c_bottom': ('curve', [(900, 271), (1000, 222)], 6),
        'chaise_side': ('curve', [(480, 330), (650, 327), (830, 322)], 5),
        'ring_crease': ('curve', [(140, 740), (300, 840), (450, 867), (625, 875), (695, 890)], 6),
        'ring_welt': ('curve', [(185, 550), (380, 605), (550, 617), (770, 602)], 5),
        'chaise_welt': ('curve', [(925, 770), (970, 760), (1020, 745), (1080, 725), (1140, 690)], 5),
        'ring_end_top': ('pt', [(786, 604)], 8),
        'ring_end_crease': ('pt', [(697, 889)], 8),
    },
}


def trace_bottom(xs, y0=680, y1=790):
    R = load('P1')[..., 0].astype(int)
    out = []
    for x in xs:
        col = R[y0:y1, x]
        blk = np.where(col < 14)[0]
        if len(blk):
            out.append((x, y0 + blk[0] - 0.5))
    return out


OBS['P1']['b_bottom'] = ('curve', trace_bottom(range(660, 835, 15)), 3)
OBS['P1']['c_bottom'] = ('curve', trace_bottom(range(880, 1205, 20)), 3)
