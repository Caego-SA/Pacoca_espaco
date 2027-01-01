"""Modela a Paçoca em 3D, em estilo desenho animado (Blender, módulo bpy).

Uso: python3 modelar_pacoca.py <pasta_de_saida> [vista ...] [--rapido]
Precisa de: pip install bpy scikit-image
Eixos: x = lado, -y = frente, z = cima. Chão em z = 0.

O estilo vem de três coisas, que também existem no Godot: cor chapada com uma
sombra só, contorno escuro (casca invertida) e traços finos sobre a superfície.
"""
import sys, math, random
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler, noise
from skimage.measure import marching_cubes

# ---------- cores (sRGB) ----------
PELO, PELO_CLARO, BRANCO = (238, 180, 108), (250, 208, 148), (255, 248, 236)
MASCARA, FOCINHO, TRACO = (104, 62, 44), (66, 38, 32), (50, 28, 22)
ROSA, LINGUA, BOCA = (246, 158, 152), (250, 118, 132), (112, 30, 38)
IRIS, PRETO = (122, 66, 28), (22, 14, 14)
ROXO, OURO, OURO_ESC = (124, 54, 190), (255, 200, 36), (176, 108, 12)
AZUL, AZUL_ESC, LARANJA, CINZA = (34, 138, 236), (30, 70, 168), (255, 132, 28), (236, 242, 250)


def lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ---------- contas de forma ----------
def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k): return -smin(-a, -b, k)


def elip(p, c, r, R=None):
    q = p - np.array(c)
    if R is not None: q = q @ R
    r = np.array(r)
    k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r ** 2, axis=-1) + 1e-9
    return k0 * (k0 - 1) / k1


def caps(p, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float)
    t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * t)


def rot(*g): return np.array(Euler([math.radians(v) for v in g]).to_matrix())


def passo(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def sim(p):
    q = p.copy(); q[..., 0] = np.abs(q[..., 0]); return q


# ---------- poses: cada pata = (ombro, pata, direção da sola) ----------
POSES = {
    'parada': dict(
        cabeca=(0, -.30, .955), giro=(0, 0, 0), tronco=((0, -.10, .44), (0, .27, .41)),
        patas=[((.13, -.14, .36), (.155, -.18, .085), (0, 0, -1)), ((-.13, -.14, .36), (-.155, -.18, .085), (0, 0, -1)),
               ((.12, .27, .34), (.155, .28, .085), (0, 0, -1)), ((-.12, .27, .34), (-.155, .28, .085), (0, 0, -1))]),
    'correndo': dict(
        cabeca=(0, -.34, .985), giro=(-4, 11, -8), tronco=((0, -.11, .50), (0, .29, .45)),
        patas=[((.14, -.18, .43), (.20, -.50, .33), (.05, -.80, -.60)), ((-.14, -.18, .42), (-.19, -.40, .15), (-.05, -.55, -.83)),
               ((.12, .30, .40), (.17, .60, .17), (0, .80, -.60)), ((-.12, .30, .42), (-.17, .68, .34), (0, .92, -.40))]),
}


class Pacoca:
    def __init__(s, pose):
        P = POSES[pose]; s.P = P
        s.HC = np.array(P['cabeca'], float); s.HR = rot(*P['giro'])
        s.MH = Matrix.Translation(Vector(s.HC)) @ Matrix(s.HR.tolist()).to_4x4()
        s.ta, s.tb = (np.array(v, float) for v in P['tronco'])
        s.pes = []
        for o, c, n in P['patas']:
            z = -np.array(n, float); z /= np.linalg.norm(z)                 # peito do pé
            f = np.array([0, -1., 0]) if abs(z[1]) < .6 else np.array([0, 0, 1. if n[1] < 0 else -1.])
            y = -(f - (f @ z) * z); y /= np.linalg.norm(y)
            s.pes.append((np.array(o, float), np.array(c, float), np.stack([np.cross(y, z), y, z], 1)))

    def loc(s, p): return (p - s.HC) @ s.HR

    def tronco(s, p):
        d = caps(p, s.ta, s.tb, .235, .215)
        return smin(d, caps(p, s.ta + [0, -.02, .06], s.HC + [0, .06, -.15], .205, .19), .06)

    def pernas(s, p):
        d = None
        for i, (o, c, R) in enumerate(s.pes):
            e = caps(p, o, c, .115 if i < 2 else .125, .082)
            e = smin(e, elip(p, c - R[:, 1] * .018, (.100, .118, .084), R), .03)
            d = e if d is None else np.minimum(d, e)
        return d

    def cab(s, q_):                                                         # q_ em coordenadas da cabeça
        q = sim(q_)
        d = elip(q_, (0, .02, .05), (.405, .350, .360))
        d = smin(d, elip(q, (.20, -.07, -.12), (.215, .225, .195)), .10)    # bochechas
        d = smin(d, elip(q_, (0, -.27, -.07), (.20, .13, .125)), .07)
        d = smin(d, elip(q, (.088, -.325, -.095), (.120, .100, .088)), .025)  # beiços
        d = smin(d, elip(q_, (0, -.245, -.262), (.170, .135, .078)), .025)    # queixo
        return d

    def boca(s, q_):
        """Boca aberta, desenhada de frente: reta em cima, redonda embaixo."""
        x, z = np.abs(q_[..., 0]), q_[..., 2]
        baixo = (np.sqrt((x / .172) ** 2 + ((z + .140) / .150) ** 2) - 1) * .15
        return np.maximum(baixo, z - np.interp(x, [0, .03, .06, .09, .12, .18], [-.158, -.170, -.173, -.163, -.143, -.118]))

    ORE_C, ORE_R = np.array([.275, .03, .425]), rot(-4, 19, 16)

    def orelhas(s, q_):
        q = sim(q_)
        d = elip(q, s.ORE_C, (.150, .052, .262), s.ORE_R)
        d = smin(d, elip(q, s.ORE_C + [-.02, .01, -.15], (.135, .075, .10), s.ORE_R), .06)
        dentro = elip(q, s.ORE_C + s.ORE_R @ np.array([0, -.052, -.010]), (.114, .052, .216), s.ORE_R)
        return smax(d, -dentro, .012), dentro

    def rabo(s, p): return caps(p, s.tb + [0, .17, .11], s.tb + [0, .225, .165], .058, .050)

    def corpo(s, p):
        q = s.loc(p)
        d = smin(s.tronco(p), s.pernas(p), .045)
        d = smin(d, s.rabo(p), .02)
        return smin(d, smin(s.cab(q), s.orelhas(q)[0], .022), .025)

    def cor(s, v):
        """Cor de fundo suave e camadas (cor, distância até a borda) de contorno nítido."""
        q0 = s.loc(v); q = sim(q0); x, y, z = q.T
        c = np.tile(lin(PELO), (len(v), 1))
        def mix(cor, m): c[:] = c * (1 - m[:, None]) + lin(cor) * m[:, None]
        cabeca = s.cab(q0) < .03
        t = (v - s.ta) @ (s.tb - s.ta) / ((s.tb - s.ta) @ (s.tb - s.ta))
        mix(PELO_CLARO, .8 * passo(.10, -.16, v[:, 2] - s.ta[2]) * (t > -1.2) * (s.tronco(v) < .01) * passo(.19, .10, np.abs(v[:, 0])))
        mix(PELO_CLARO, .7 * cabeca * np.exp(-(((x - .27) / .11) ** 2 + ((z + .08) / .10) ** 2)) * (y < 0))
        fora = lambda d, lim: np.maximum(d, np.maximum(s.cab(q0) - .04, (y - lim) * .6))
        olho = (np.sqrt(((x - .206) / .126) ** 2 + ((z - .104) / .144) ** 2) - 1) * .13
        m1 = np.sqrt((x / .262) ** 2 + ((z + .115) / .145) ** 2) - 1
        m2 = np.sqrt((x / .120) ** 2 + (z / .105) ** 2) - 1
        m3 = np.sqrt((x / .200) ** 2 + ((z + .250) / .096) ** 2) - 1
        foc = smin(smin(m1, m2, .25), m3, .15) * .13
        boca = np.maximum(s.boca(q0), (y + .12) * .6)
        _, d = s.orelhas(q0)
        return c, [(MASCARA, s.rabo(v) - .006), (BRANCO, np.maximum(elip(v, s.tb + [0, .20, -.035], (.100, .09, .100)), .05 - s.cab(q0))),
                   (MASCARA, fora(olho, -.05)), (MASCARA, fora(foc, -.10)),
                   (TRACO, boca - .006), (BOCA, boca), (ROSA, np.maximum(d - .005, .19 - z))]


# ---------- malhas ----------
def objeto(nome, me):
    ob = bpy.data.objects.new(nome, me); bpy.context.collection.objects.link(ob); return ob


def malha(f, lo, hi, h, nome):
    ax = [np.arange(l, u + h, h) for l, u in zip(lo, hi)]
    g = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    v = np.concatenate([f(g[i:i + 16]) for i in range(0, g.shape[0], 16)])
    vs, fs, _, _ = marching_cubes(v, 0, spacing=(h,) * 3); vs = vs + np.array(lo)
    e = 2e-3
    n = np.stack([f(vs + np.eye(3)[i] * e) - f(vs - np.eye(3)[i] * e) for i in range(3)], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    a, b, c = vs[fs[:, 0]], vs[fs[:, 1]], vs[fs[:, 2]]
    if np.mean(np.einsum('ij,ij->i', np.cross(b - a, c - a), n[fs[:, 0]])) < 0: fs = fs[:, ::-1]
    me = bpy.data.meshes.new(nome); me.from_pydata(vs.tolist(), [], fs.tolist()); me.shade_smooth()
    me.normals_split_custom_set_from_vertices(n.tolist())
    return objeto(nome, me), vs


def pintar(ob, cor):
    a = ob.data.color_attributes.new('Cor', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.c_[cor, np.ones(len(cor))].astype(np.float32).ravel())


def camadas(ob, lista):
    """Guarda a distância até a borda em cada ponto; o material corta a borda nítida."""
    for i, (cor, d) in enumerate(lista):
        a = ob.data.attributes.new(f'c{i}', 'FLOAT', 'POINT'); a.data.foreach_set('value', d.astype(np.float32))
    return tuple((f'c{i}', cor) for i, (cor, _) in enumerate(lista))


LUZ = Vector((-.55, -.60, .85)).normalized()
_mats = {}


def toon(cor=None, brilho=0., chapado=False, sombra=(.80, .62, .60), cam=()):
    """Cor chapada com uma única sombra de borda nítida e, se pedido, um brilho."""
    k = (cor, brilho, chapado, sombra, cam)
    if k in _mats: return _mats[k]
    m = bpy.data.materials.new('Toon'); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; N.clear()
    sai, em = N.new('ShaderNodeOutputMaterial'), N.new('ShaderNodeEmission'); L.new(em.outputs[0], sai.inputs[0])
    if cor is None:
        base = N.new('ShaderNodeVertexColor'); base.layer_name = 'Cor'
    else:
        base = N.new('ShaderNodeRGB'); base.outputs[0].default_value = (*lin(cor), 1)
    for nome, cc in cam:
        at, mr, mx = N.new('ShaderNodeAttribute'), N.new('ShaderNodeMapRange'), N.new('ShaderNodeMix')
        at.attribute_name = nome; mr.inputs['From Min'].default_value = .0008; mr.inputs['From Max'].default_value = -.0008
        mx.data_type = 'RGBA'; mx.inputs[7].default_value = (*lin(cc), 1)
        L.new(at.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs[0], mx.inputs[0]); L.new(base.outputs[0] if base else fio, mx.inputs[6])
        fio = mx.outputs[2]; base = None
    if base: fio = base.outputs[0]
    if chapado:
        L.new(fio, em.inputs[0]); _mats[k] = m; return m
    geo, dot = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    L.new(geo.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = LUZ
    def degrau(ent, a, b):
        r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'
        r.inputs['From Min'].default_value = a; r.inputs['From Max'].default_value = b; L.new(ent, r.inputs['Value']); return r.outputs[0]
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .16; ao.samples = 8
    mn = N.new('ShaderNodeMath'); mn.operation = 'MINIMUM'
    L.new(degrau(dot.outputs['Value'], -.14, -.04), mn.inputs[0]); L.new(degrau(ao.outputs['AO'], .38, .62), mn.inputs[1])
    tom = N.new('ShaderNodeMix'); tom.data_type = 'RGBA'; L.new(mn.outputs[0], tom.inputs[0])
    tom.inputs[6].default_value = (*sombra, 1); tom.inputs[7].default_value = (1, 1, 1, 1)
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
    L.new(fio, mul.inputs[6]); L.new(tom.outputs[2], mul.inputs[7]); fim = mul.outputs[2]
    if brilho:
        g = N.new('ShaderNodeMix'); g.data_type = 'RGBA'; g.inputs[7].default_value = (1, 1, 1, 1)
        q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = brilho
        L.new(degrau(dot.outputs['Value'], .93, .96), q.inputs[0]); L.new(q.outputs[0], g.inputs[0]); L.new(fim, g.inputs[6]); fim = g.outputs[2]
    L.new(fim, em.inputs[0]); _mats[k] = m; return m


def mat_contorno(cor=TRACO):
    k = ('contorno', cor)
    if k in _mats: return _mats[k]
    m = bpy.data.materials.new('Contorno'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; N.clear()
    s, g, x = N.new('ShaderNodeOutputMaterial'), N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeMixShader')
    a, b = N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeEmission'); b.inputs[0].default_value = (*lin(cor), 1)
    L.new(g.outputs['Backfacing'], x.inputs[0]); L.new(a.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2]); L.new(x.outputs[0], s.inputs[0])
    _mats[k] = m; return m


def contornar(o, esp, cor=TRACO):
    """Casca invertida: cópia um pouco maior, visível só por trás."""
    bpy.context.view_layer.update()
    av = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(av)
    me.transform(o.matrix_world)
    n = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', n)
    c = np.zeros_like(n); me.vertices.foreach_get('co', c); me.vertices.foreach_set('co', c + n * esp)
    me.materials.clear(); me.materials.append(mat_contorno(cor)); k = objeto(o.name + '_contorno', me); k.visible_shadow = False
    k.visible_diffuse = False
    return k


def esfera(c, r, m, seg=48, M=None, nome='esfera'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=(0, 0, 0))
    o = bpy.context.object; o.name = nome; bpy.ops.object.shade_smooth(); o.data.materials.append(m)
    r = r if hasattr(r, '__len__') else (r,) * 3
    o.data.transform(Matrix.Diagonal((*r, 1)))
    o.matrix_world = (M or Matrix()) @ Matrix.Translation(Vector(c)); return o


def cilindro(c, n, r, h, m, ch=.006, seg=64, M=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=seg, location=(0, 0, 0)); o = bpy.context.object
    b = o.modifiers.new('b', 'BEVEL'); b.width = ch; b.segments = 4; bpy.ops.object.shade_smooth(); o.data.materials.append(m)
    o.matrix_world = (M or Matrix()) @ Matrix.Translation(Vector(c)) @ Vector(n).to_track_quat('Z', 'Y').to_matrix().to_4x4(); return o


def tubo(pts, r, cor, M=None, ponta=True, m=None):
    cu = bpy.data.curves.new('traco', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 5; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (p, c) in enumerate(zip(sp.points, pts)):
        p.co = (*c, 1); p.radius = (.25 + .75 * max(0., math.sin(math.pi * i / (len(pts) - 1))) ** .6) if ponta else 1
    o = objeto('traco', cu); cu.materials.append(m or toon(cor, chapado=True)); o.matrix_world = M or Matrix(); return o


def na_superficie(f, xz, folga=.0):
    """Projeta pontos (x, z) da frente da cabeça até encostar na superfície."""
    p = np.array([[x, -.75, z] for x, z in xz], float)
    for _ in range(200): p[:, 1] += np.clip(f(p), 0, .02) * .7
    p[:, 1] -= folga; return p


def arco(a, b, c, n=28):
    t = np.linspace(0, 1, n)[:, None]; a, b, c = map(np.array, (a, b, c)); return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c


def faixa(P, c, n, R, alt, esp, m, achat=1.0):
    """Coleira em forma de fita."""
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=1, major_segments=128, minor_segments=24)
    o = bpy.context.object
    for v in o.data.vertices:
        r = math.hypot(v.co.x, v.co.y); u = Vector((v.co.x / r, v.co.y / r, 0)); k = r - R
        q = u * (R + k * esp) + Vector((0, 0, v.co.z * alt)); q.y *= achat; v.co = q
    bpy.ops.object.shade_smooth(); o.data.materials.append(m)
    o.matrix_world = Matrix.Translation(Vector(c)) @ Vector(n).to_track_quat('Z', 'Y').to_matrix().to_4x4(); return o


def patinha(M, r, m, prof):
    """Desenho de pata no plano XY local."""
    L = [esfera((0, -.30 * r, 0), (.40 * r, .32 * r, prof), m, 32, M)]
    for x, y, k in ((-.52, .12, .17), (-.19, .42, .19), (.19, .42, .19), (.52, .12, .17)):
        L.append(esfera((x * r, y * r, 0), (k * r, k * 1.25 * r, prof), m, 24, M))
    return L


def construir(pose, h, traje):
    P = Pacoca(pose); objs = []; fino, grosso = .006, .0125
    corpo, v = malha(P.corpo, (-.60, -.80, -.02), (.60, .86, 1.90), h, 'Pacoca_corpo')
    c, cm = P.cor(v); pintar(corpo, c); corpo.data.materials.append(toon(cam=camadas(corpo, cm))); contornar(corpo, grosso)
    H = P.MH
    for s in (1, -1):
        # olho: uma peça só, com íris, pupila e brilhos pintados
        E = H @ Matrix.Translation((s * .198, -.268, .092)) @ Euler((math.radians(-5), 0, math.radians(s * 24))).to_matrix().to_4x4()
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=1); o = bpy.context.object; bpy.ops.object.shade_smooth()
        o.data.transform(Matrix.Diagonal((.112, .070, .128, 1)))
        w = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', w); w = w.reshape(-1, 3).astype(float)
        c = np.tile(lin((255, 255, 255)), (len(w), 1)); ex, ez = w[:, 0] + s * .016, w[:, 2] - .004
        def disco(cor, x, z, r, a=1.12, e=.0015):
            m = passo(e, -e, (np.sqrt((ex - x) ** 2 + ((ez - z) / a) ** 2) - r)) * (w[:, 1] < 0); c[:] = c * (1 - m[:, None]) + lin(cor) * m[:, None]
        disco(IRIS, 0, 0, .097, 1.17); disco(PRETO, 0, .010, .079, 1.17)
        disco((196, 120, 54), 0, -.084, .026, .45)
        disco((255, 255, 255), -.028, .048, .027, 1.1); disco((255, 255, 255), 0.030, -.036, .012, 1)
        pintar(o, c); o.data.materials.append(toon(None, chapado=True)); o.matrix_world = E; contornar(o, .008)
        # pálpebra de cima, mais grossa
        tubo([(.110 * math.cos(t), -.070 * .42 - .012, .126 * math.sin(t)) for t in np.linspace(.30, math.pi - .30, 30)], .0115, TRACO, E)
        # sobrancelha curtinha
        tubo(na_superficie(P.cab, arco((s * .125, .262), (s * .175, .305), (s * .232, .272)), .002), .0155, TRACO, H)
        # sorriso que sobe pela bochecha
        tubo(na_superficie(P.cab, arco((s * .100, -.140), (s * .215, -.150), (s * .272, -.045)), .001), .0075, TRACO, H)
        tubo(na_superficie(P.cab, arco((s * .252, -.052), (s * .275, -.034), (s * .294, -.040), 12), .001), .0065, TRACO, H)
        # beiço de cima
        tubo(na_superficie(P.cab, arco((0, -.158), (s * .055, -.188), (s * .112, -.138)), .002), .0070, TRACO, H)
    tubo(na_superficie(P.cab, arco((0, -.045), (0, -.10), (0, -.160)), .001), .0065, TRACO, H)
    # nariz
    nz = lambda p: smax(smin(elip(p, (0, -.418, .004), (.070, .042, .040)), elip(sim(p), (.036, -.412, -.010), (.038, .034, .028)), .02),
                        -elip(sim(p), (.034, -.452, -.010), (.014, .018, .010)), .004)
    n, _ = malha(nz, (-.1, -.48, -.06), (.1, -.35, .07), h / 2, 'Nariz'); n.data.materials.append(toon(FOCINHO)); n.matrix_world = H; contornar(n, fino)
    esfera((-.020, -.452, .026), (.022, .006, .008), toon((176, 128, 112), chapado=True), 24, H)
    # língua, caindo para fora da boca
    def lg(p):
        d = smin(elip(p, (0, -.33, -.240), (.100, .12, .026)), elip(p, (.012, -.408, -.290), (.082, .042, .078), rot(-18, 0, 0)), .03)
        return d
    l, _ = malha(lg, (-.14, -.50, -.40), (.14, -.18, -.16), h / 2, 'Lingua'); l.data.materials.append(toon(LINGUA)); l.matrix_world = H; contornar(l, fino)
    yy = lambda f, z, x=.008: min((y for y in np.linspace(-.5, -.3, 300) if f(np.array([[x, y, z]]))[0] < 0), default=-.4)
    tubo([(.008 + .004 * i / 9, yy(lg, zz) - .001, zz) for i, zz in enumerate(np.linspace(-.245, -.320, 10))], .004, (206, 70, 92), H)
    # patas: dedos e almofadinhas
    for o_, c_, R in P.pes:
        M = Matrix.Translation(Vector(c_ - R[:, 1] * .018)) @ Matrix(R.tolist()).to_4x4()
        for x in (-.034, .034):
            k = math.sqrt(1 - (x / .100) ** 2)
            tubo([(x * (1 + .15 * math.cos(a)), -.119 * k * math.cos(a), .085 * k * math.sin(a)) for a in np.linspace(-.25, .85, 14)], .0062, TRACO, M)
        S = M @ Matrix.Translation((0, 0, -.078)) @ Matrix.Rotation(math.pi, 4, 'Y') @ Matrix.Rotation(math.pi, 4, 'Z')
        if pose == 'correndo':
            for k in patinha(S @ Matrix.Scale(1, 4), .098, toon(MASCARA), .014): contornar(k, .003)
    # coleira e medalha
    eixo = Vector(P.HC - P.ta + [0, -.02, -.10]).normalized(); cc = Vector(P.ta) + (Vector(P.HC) - Vector(P.ta)) * .41 + Vector((0, -.01, 0))
    co = faixa(P, cc, eixo, .222, .040, .022, toon(ROXO)); contornar(co, .009)
    fr = Vector((0, -1, 0)); fr = (fr - eixo * fr.dot(eixo)).normalized(); md = (fr + Vector((0, 0, .10))).normalized()
    mc = cc + fr * .256 + Vector((0, -.010, -.090)); Q = Matrix.Translation(mc) @ md.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    contornar(cilindro((0, 0, 0), (0, 0, 1), .078, .026, toon(OURO, .0), .008, M=Q), .008)
    cilindro((0, 0, .0135), (0, 0, 1), .064, .003, toon((255, 222, 92)), .001, M=Q)
    patinha(Q @ Matrix.Translation((0, 0, .015)), .050, toon(OURO_ESC, chapado=True), .003)
    a = tubo([(0, .082 + .028 * math.cos(t), -.004 + .024 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 24)], .009, OURO, Q, False, toon(OURO)); contornar(a, .005)
    if traje: vestir(P, h)
    return P


def vestir(P, h):
    eixo = (P.tb - P.ta) / np.linalg.norm(P.tb - P.ta)
    ao_longo = lambda p: (p - P.ta) @ eixo
    f_frente = lambda p: -(p[..., 1] - P.ta[1]) * .75 + (p[..., 2] - P.ta[2]) * .66 - .215
    f_tras = lambda p: ao_longo(p) - .300
    def mangas(p):                                                          # pernas da frente
        return np.minimum(*[caps(p, o, c, .115, .082) for o, c, _ in P.pes[:2]])
    def ombro(p):                                                           # bainha da manga
        return np.maximum(*[np.where((p[..., 0] > 0) == (o[0] > 0), (p - o) @ ((c - o) / np.linalg.norm(c - o)) - .085, -9)
                            for o, c, _ in P.pes[:2]])
    def f(p):
        t, m = P.tronco(p), mangas(p); d = smin(t, smax(m, ombro(p), .012), .05)
        d = smax(smax(d - .022, f_tras(p), .018), f_frente(p), .018)
        return smax(d, -(smin(t, m, .045) - .002), .004)
    lo = np.minimum(P.ta, P.tb) - .30; hi = np.maximum(P.ta, P.tb) + .32
    c_, v = malha(f, lo, hi, h, 'Colete'); c = np.tile(lin(AZUL), (len(v), 1))
    a, b = f_frente(v), f_tras(v); borda = np.maximum(a, b)
    manga = np.maximum(-.022 - ombro(v), np.maximum(.030 - P.tronco(v), mangas(v) - .05))
    pintar(c_, c); c_.data.materials.append(toon(cam=camadas(c_, [(CINZA, -.062 - borda), (LARANJA, -.040 - borda), (LARANJA, manga)]))); contornar(c_, .010)
    top = P.ta + eixo * .17 + [0, 0, .245]; T = Matrix.Translation(Vector(top)) @ Vector(eixo).to_track_quat('Y', 'Z').to_matrix().to_4x4()
    bpy.ops.mesh.primitive_cube_add(); k = bpy.context.object; k.data.transform(Matrix.Diagonal((.095, .115, .060, 1)))
    m = k.modifiers.new('b', 'BEVEL'); m.width = .035; m.segments = 6; bpy.ops.object.shade_smooth(); k.data.materials.append(toon(CINZA)); k.matrix_world = T; contornar(k, .009)
    for s in (1, -1):
        contornar(esfera((s * .118, .02, 0), (.056, .130, .056), toon(LARANJA, .6), 48, T), .009)
        contornar(cilindro((s * .118, .150, 0), (0, 1, 0), .042, .050, toon(AZUL_ESC), .010, M=T), .008)
        p0 = P.ta + eixo * .15 + [s * .5, 0, .03]
        for _ in range(80): p0[0] -= s * float(P.tronco(p0[None])[0] - .022)
        D = Matrix.Translation(Vector(p0)) @ Vector((s, 0, .15)).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
        contornar(cilindro((0, 0, 0), (0, 0, 1), .072, .014, toon(CINZA), .005, M=D), .006); estrela(D @ Matrix.Translation((0, 0, .008)), .056, .006, toon(LARANJA))


def estrela(M, r, esp, m, chanfro=.002):
    bpy.ops.mesh.primitive_circle_add(vertices=10, radius=1, fill_type='NGON'); o = bpy.context.object
    for i, v in enumerate(o.data.vertices): v.co = v.co.normalized() * (r if i % 2 == 0 else r * .56)
    a = o.modifiers.new('s', 'SOLIDIFY'); a.thickness = esp; a.offset = 0
    b = o.modifiers.new('b', 'BEVEL'); b.width = chanfro; b.segments = 5
    bpy.ops.object.shade_smooth(); o.data.materials.append(m); o.matrix_world = M; return o


# ---------- cenários ----------
def ceu(pares):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']
    g, s, r = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeValToRGB')
    t.links.new(g.outputs['Generated'], s.inputs[0]); t.links.new(s.outputs[2], r.inputs[0]); t.links.new(r.outputs[0], bg.inputs[0])
    E = r.color_ramp.elements
    for i, (p, c) in enumerate(pares):
        e = E[i] if i < 2 else E.new(p); e.position = p; e.color = (*lin(c), 1)


def sombra_no_chao(x, y, z, rx, ry, cor):
    s = esfera((x, y, z), (rx, ry, .004), toon(cor, chapado=True), 64); s.name = 'Sombra'


def estudio(P):
    ceu([(0, (255, 214, 140)), (1, (255, 214, 140))])
    sombra_no_chao(0, .06, -.004, .36, .50, (232, 176, 100))


def quintal(P):
    """Cena do planeta Quintal, no estilo do jogo."""
    random.seed(4); ceu([(0, (255, 170, 196)), (.50, (44, 42, 150)), (.16, (196, 104, 226)), (.30, (104, 66, 206))])
    R, yc = 9.0, .1; z = lambda x, y: -R + math.sqrt(R * R - x * x - (y - yc) ** 2)
    GR, GR2, CA = (124, 212, 62), (52, 164, 84), (64, 176, 76)
    esc = (.62, .80, .70); cont = (28, 70, 50)
    esfera((0, yc, -R), R, toon(GR, sombra=esc), 256)
    for x, y, r in ((-2.4, 4.4, .95), (2.5, 4.6, 1.1), (.2, 6.2, 1.5), (-4.6, 5.0, 1.4), (4.9, 4.4, 1.2)):
        for dx, k in ((0, 1), (-.7, .7), (.75, .65)):
            contornar(esfera((x + dx * r, y, z(x, y) + .05), (r * k, r * k, r * k * .8), toon(GR2, sombra=esc)), .03, cont)
    def flor(x, y, alt, r, cor, inc):
        b = Vector((x, y, z(x, y))); t = b + Vector((inc * alt, 0, alt))
        pts = [tuple(b.lerp(t, k) + Vector((-inc * alt * .9 * math.sin(math.pi * k) * .4, 0, 0))) for k in np.linspace(0, 1, 24)]
        contornar(tubo(pts, r * .10, CA, None, False, toon(CA, sombra=esc)), .014, cont)
        n = Vector((-x * .12, -1, .30)).normalized(); qd = n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for i in range(9):
            a = i * 2 * math.pi / 9
            M = Matrix.Translation(t) @ qd @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((r * .66, 0, -.02 * (i % 2)))
            contornar(esfera((0, 0, 0), (r * .42, r * .235, r * .07), toon(cor), 32, M), .014, (120, 30, 70) if cor[1] < 200 else (150, 96, 40))
        contornar(esfera((0, 0, 0), (r * .36, r * .36, r * .22), toon((255, 196, 30), .7), 48, Matrix.Translation(t + n * r * .05) @ qd), .014, (150, 80, 10))
        for l in (-1, 1):
            M = Matrix.Translation(Vector(pts[8]) + Vector((l * r * .46, 0, .06))) @ Euler((.5, -l * .5, 0)).to_matrix().to_4x4()
            contornar(esfera((0, 0, 0), (r * .44, r * .17, r * .06), toon(CA, sombra=esc), 32, M), .012, cont)
    flor(-1.45, 1.9, 1.75, .66, (255, 104, 172), -.14); flor(2.0, 2.2, 1.45, .70, (255, 250, 240), .12)
    flor(-3.0, 3.4, 2.6, .80, (255, 250, 240), -.06); flor(3.5, 3.7, 2.6, .85, (255, 104, 172), .08)
    for x, y, a, cor in ((1.75, 1.0, .32, (255, 92, 110)), (-1.35, .55, .25, (150, 96, 240)), (2.5, 1.5, .24, (150, 96, 240))):
        zz = z(x, y); contornar(cilindro((x, y, zz + a * .4), (0, 0, 1), a * .26, a * .95, toon((255, 240, 214)), a * .1), .009)
        contornar(esfera((x, y, zz + a * .85), (a * .78, a * .78, a * .55), toon(cor, .5)), .010)
        for px, pz, pr in ((-.25, .22, .15), (.28, .12, .12), (.02, .40, .11)):
            d = Vector((px, -math.sqrt(max(.05, 1 - px * px - pz * pz * 3)) * .9, pz * 1.5)).normalized()
            esfera(Vector((x, y, zz + a * .85)) + Vector((d.x * .78, d.y * .78, d.z * .55)) * a, a * pr, toon((255, 246, 230), chapado=True), 24)
    for _ in range(80):
        x, y = random.uniform(-2.8, 2.8), random.uniform(-1.9, 2.6)
        for i in (-1, 0, 1):
            g = random.uniform(.05, .09); tubo([(x + i * .018, y, z(x, y) - .01), (x + i * .032, y, z(x, y) + g * .6), (x + i * .062, y, z(x, y) + g)], .008, GR2, None, False, toon(GR2, chapado=True))
    contornar(esfera((-5.6, 22, 8.6), 1.9, toon((255, 176, 92), sombra=(.86, .55, .66)), 96), .07, (110, 40, 110))
    an = faixa(P, (-5.6, 22, 8.6), (.35, -.50, 1), 2.9, .05, .34, toon((255, 236, 180), chapado=True)); contornar(an, .05, (110, 40, 110))
    for _ in range(60): esfera((random.uniform(-15, 15), 28, random.uniform(5, 17)), random.uniform(.03, .08), toon((255, 250, 226), chapado=True), 8)
    for x, y, zz, g in ((-.80, -.45, .62, .3), (.92, -.10, .95, -.2), (.66, -.75, .22, .2), (-.98, .25, 1.20, -.3)):
        contornar(estrela(Matrix.Translation((x, y, zz)) @ Euler((math.pi / 2, g, 0)).to_matrix().to_4x4(), .115, .055, toon((255, 206, 50), 0), .022), .010, (150, 84, 10))
    sombra_no_chao(.02, .08, z(0, .1) - .001, .42, .62, (70, 160, 62))


VISTAS = {  # pose, traje, cenário, câmera, alvo, lente
    'frente': ('parada', 0, estudio, (0, -6, .90), (0, 0, .80), 92),
    'lado': ('parada', 0, estudio, (-6, -.05, .95), (0, -.05, .80), 92),
    'tras': ('parada', 0, estudio, (2.4, 5.2, 1.5), (0, 0, .78), 92),
    'tres_quartos': ('parada', 1, estudio, (-2.9, -5.1, 1.2), (0, -.03, .80), 92),
    'rosto': ('parada', 0, estudio, (-1.3, -4.6, 1.15), (0, -.30, 1.06), 125),
    'correndo': ('correndo', 0, quintal, (-2.5, -4.9, .75), (.05, -.02, .88), 90),
    'patrulheira': ('correndo', 1, quintal, (-2.5, -4.9, .75), (.05, -.02, .88), 90),
}


def main():
    a = sys.argv[1:]; rapido = '--rapido' in a; a = [x for x in a if not x.startswith('--')]
    for n in a[1:] or list(VISTAS):
        pose, traje, fundo, pos, alvo, lente = VISTAS[n]
        bpy.ops.wm.read_factory_settings(use_empty=True); _mats.clear()
        P = construir(pose, .010 if rapido else .0065, traje); fundo(P)
        s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 12 if rapido else 32; s.cycles.use_denoising = True
        s.cycles.max_bounces = 0; s.cycles.transparent_max_bounces = 48; s.cycles.use_adaptive_sampling = False
        s.render.resolution_x = s.render.resolution_y = 560 if rapido else 1300; s.view_settings.view_transform = 'Standard'
        cam = objeto('camera', bpy.data.cameras.new('c')); s.camera = cam; cam.location = pos; cam.data.lens = lente
        cam.rotation_euler = (Vector(alvo) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        s.render.filepath = f'{a[0]}/{n}.png'; bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
