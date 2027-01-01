"""Modela a Paçoca em 3D (Blender, módulo bpy) a partir das marcas das fotos.

Uso: python3 modelar_pacoca.py <pasta_de_saida> [vista ...] [--rapido] [--glb]
Precisa de: pip install bpy scikit-image
Eixos: x = lado, -y = frente, z = cima. Chão em z = 0.
"""
import sys, math
import numpy as np
import bpy
from mathutils import Vector
from skimage.measure import marching_cubes

# ---------- cores tiradas das fotos (sRGB) ----------
CAR, CAR_ESC, CAR_CLARO = (222, 142, 66), (186, 104, 40), (248, 204, 146)
MASCARA, GRISALHO, BRANCO = (66, 62, 67), (196, 188, 182), (246, 240, 230)
ORELHA, PRETO = (104, 78, 76), (22, 19, 20)
AZUL, AZUL_ESC, LARANJA, OURO, CINZA = (22, 122, 214), (28, 50, 128), (255, 122, 24), (214, 160, 52), (206, 214, 222)


def lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ---------- formas ----------
def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def elip(p, c, r, rot=None):
    q = p - np.array(c)
    if rot is not None:
        q = q @ rot
    r = np.array(r)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / r ** 2, axis=-1) + 1e-9
    return k0 * (k0 - 1) / k1


def caps(p, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float)
    t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * t)


def rot(rx, ry, rz):
    from mathutils import Euler
    return np.array(Euler([math.radians(v) for v in (rx, ry, rz)]).to_matrix())


def passo(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


OLHO, R_OLHO = np.array([.160, -.745, .885]), .092
ORE_C = np.array([.205, -.50, 1.165])
ORE_R = rot(-6, 13, 24)          # inclinada para fora e virada para a frente


def sim(p):
    q = p.copy(); q[..., 0] = np.abs(q[..., 0]); return q


def f_tronco(p):
    d = caps(p, (0, -.24, .50), (0, .36, .50), .255, .21)
    d = smin(d, elip(p, (0, -.32, .47), (.235, .18, .23)), .10)          # peito
    d = smin(d, elip(p, (0, .42, .50), (.205, .19, .19)), .08)           # garupa
    return smin(d, caps(p, (0, -.50, .76), (0, -.26, .58), .205, .245), .10)


def f_pernas(p):
    q = sim(p)
    d = caps(q, (.165, -.28, .42), (.18, -.30, .10), .105, .062)
    d = smin(d, elip(q, (.18, -.335, .052), (.078, .095, .052)), .04)
    t = elip(q, (.145, .40, .40), (.10, .155, .18))
    t = smin(t, caps(q, (.165, .36, .30), (.175, .50, .20), .085, .052), .06)
    t = smin(t, caps(q, (.175, .50, .20), (.178, .45, .07), .05, .048), .04)
    t = smin(t, elip(q, (.18, .405, .048), (.07, .09, .048)), .04)
    d = np.minimum(d, t)
    for cy, s in ((-.405, 1.0), (.335, .9)):
        for i, dx in enumerate((-.051, -.018, .018, .051)):
            y = cy + (.016 if i in (0, 3) else 0)
            d = smin(d, elip(q, (.18 + dx * s, y, .037), (.021, .036, .035)), .012)
    return d


def f_cabeca(p):
    q = sim(p)
    d = elip(p, (0, -.56, .865), (.285, .235, .225))
    d = smin(d, elip(q, (.15, -.57, .955), (.14, .17, .12)), .08)        # testa larga
    d = smin(d, elip(q, (.17, -.65, .755), (.135, .135, .125)), .08)     # bochechas
    d = smin(d, elip(p, (0, -.775, .775), (.150, .095, .09)), .05)
    for sx in (1, -1):                                                   # beiços
        d = smin(d, elip(p, (sx * .092, -.805, .712), (.110, .088, .098)), .012)
    d = smin(d, elip(p, (0, -.785, .632), (.085, .075, .042)), .010)     # queixo
    # dobra sobre o nariz
    d = smin(d, caps(q, (0, -.83, .893), (.095, -.825, .845), .026, .026), .025)
    d = smin(d, caps(q, (.095, -.825, .845), (.165, -.775, .745), .026, .018), .03)
    # ruga vertical da testa
    d = smax(d, -caps(p, (0, -.805, .955), (0, -.75, 1.06), .012, .006), .03)
    # encaixe dos olhos
    de = np.linalg.norm(q - OLHO, axis=-1)
    d = smax(d, -(de - R_OLHO), .012)
    # pálpebras: casca fina em volta do olho, aberta na frente
    w = (q - OLHO) / R_OLHO
    casca = np.abs(de - R_OLHO * 1.04) - .0085
    cima = smax(casca, (.84 - (w[..., 2] - .10 * w[..., 0] + .15 * (w[..., 1] + 1))) * R_OLHO, .008)
    baixo = smax(casca, (w[..., 2] + .78 - .25 * (w[..., 1] + 1)) * R_OLHO, .008)
    return smin(smin(d, cima, .018), baixo, .018)


def f_orelhas(p):
    q = sim(p)
    d = elip(q, ORE_C, (.108, .038, .188), ORE_R)
    d = smin(d, elip(q, ORE_C + np.array([-.012, .01, -.12]), (.10, .06, .08), ORE_R), .05)
    dentro = elip(q, ORE_C + ORE_R @ np.array([0, -.040, .002]), (.082, .044, .158), ORE_R)
    return smax(d, -dentro, .012), dentro


def f_corpo(p):
    d = smin(f_tronco(p), f_pernas(p), .05)
    d = smin(d, elip(p, (0, .615, .575), (.04, .055, .045)), .03)        # cotoco do rabo
    d = smin(d, f_cabeca(p), .05)
    return smin(d, f_orelhas(p)[0], .035)


def f_colete(p):
    d = f_tronco(p) - .020
    q = sim(p)
    d = smax(d, (p[..., 1] - .24 + .10 * (.5 - p[..., 2])), .02)
    plano = (-(p[..., 1] + .41) * .80 + (p[..., 2] - .70) * .55)
    d = smax(d, plano, .02)
    return smax(d, -(f_tronco(p) - .002), .004)


def malha(f, lo, hi, h, nome):
    ax = [np.arange(l, u + h, h) for l, u in zip(lo, hi)]
    g = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    v = np.concatenate([f(g[i:i + 24]) for i in range(0, g.shape[0], 24)])
    vs, fs, _, _ = marching_cubes(v, 0, spacing=(h,) * 3)
    vs = vs + np.array(lo)
    me = bpy.data.meshes.new(nome)
    me.from_pydata(vs.tolist(), [], fs[:, ::-1].tolist())
    me.shade_smooth()
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    # normais coerentes para fora
    e = 1e-3
    n = np.array([p.normal for p in me.polygons][:400]); c = np.array([p.center for p in me.polygons][:400])
    if np.mean(f(c + n * e) - f(c - n * e)) < 0:
        me.flip_normals()
    return ob, vs


def pintar(ob, cor):
    a = ob.data.color_attributes.new('Cor', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.c_[cor, np.ones(len(cor))].astype(np.float32).ravel())


def ruido(v, esc, sem=0):
    from mathutils import noise
    o = Vector((sem * 7.3, sem * 3.1, 0))
    return np.array([noise.noise(Vector(x) * esc + o) for x in v.tolist()])


def cor_pelo(v):
    q = sim(v); x, y, z = q.T
    c = np.tile(lin(CAR), (len(v), 1))
    def mix(cor, m): c[:] = c * (1 - m[:, None]) + lin(cor) * m[:, None]
    corpo = passo(-.46, -.30, y)
    # dorso mais escuro, com salpicos claros como na foto
    mix(CAR_ESC, .75 * corpo * passo(.48, .70, z))
    mix(CAR_CLARO, .55 * corpo * passo(.50, .66, z) * passo(.12, .34, ruido(v * [1, .6, 1], 34)))
    mix(CAR_CLARO, .75 * corpo * passo(.42, .27, z) * passo(.17, .05, x))  # barriga
    mix(CAR_CLARO, .65 * passo(-.33, -.45, y) * passo(.66, .50, z) * passo(.18, .04, x) * passo(.25, .32, z))
    mix(CAR_CLARO, .60 * np.exp(-((y + .33) - .5 * (z - .62)) ** 2 / .0009) * passo(.46, .58, z) * passo(.06, .13, x))  # dobra do pescoço
    mix((150, 88, 44), .55 * passo(.20, .05, z))                          # patas mais escuras
    branco = np.exp(-(((x) / .075) ** 2 + ((y - .62) / .07) ** 2 + ((z - .46) / .105) ** 2) ** 2)
    mix(BRANCO, np.clip(1.25 * branco, 0, 1))                             # mancha branca atrás
    cab = passo(-.44, -.52, y)
    mix(CAR_CLARO, .55 * cab * np.exp(-(((x - .20) / .10) ** 2 + ((z - .77) / .09) ** 2)))
    mix(CAR_ESC, .55 * cab * np.exp(-((x / .05) ** 2 + ((z - .96) / .07) ** 2)))
    # sobrancelhas claras
    so = np.exp(-(((x - .125) / .040) ** 2 + ((z - 1.012) / .024) ** 2)) * passo(-.64, -.70, y)
    mix((244, 226, 200), .85 * so)
    # focinho: laterais grisalhas e máscara escura no centro
    foc = passo(-.765, -.815, y)
    mix(GRISALHO, .85 * foc * passo(.84, .78, z) * passo(.07, .125, x + .15 * (.72 - z)))
    m = foc * passo(.165, .085, x + .05 * ruido(v, 22, 2)) * passo(.895, .855, z + .25 * x)
    mix(MASCARA, .95 * m)
    mix(GRISALHO, .55 * passo(-.79, -.82, y) * passo(.675, .655, z) * passo(.07, .03, x))  # queixo
    beico = np.abs(z - (.630 + 1.0 * np.maximum(x - .08, 0) ** 1.5)) < .010
    mix(PRETO, .9 * beico * passo(-.73, -.77, y) * (x < .155))
    # contorno preto dos olhos
    do = np.linalg.norm(q - OLHO, axis=1)
    wz = ((q - OLHO) / R_OLHO)
    perto = passo(R_OLHO + .017, R_OLHO + .011, do)
    aberto = wz[:, 2] - .10 * wz[:, 0] + .15 * (wz[:, 1] + 1)
    mix(PRETO, perto * np.maximum(passo(1.04, .94, aberto), passo(-.5, -.7, wz[:, 2])))
    mix(MASCARA, .30 * passo(R_OLHO + .045, R_OLHO + .02, do))
    # orelhas
    _, d = f_orelhas(v)
    na_or = passo(.96, 1.05, z)
    mix(ORELHA, na_or * passo(.010, .001, d))
    l = (q - ORE_C) @ ORE_R
    mix(CAR_CLARO, .55 * na_or * passo(.006, .001, d) * passo(.020, .060, np.abs(l[:, 0])) * passo(.10, -.06, l[:, 2]))
    borda = np.sqrt((l[:, 0] / .108) ** 2 + (l[:, 2] / .185) ** 2)
    mix((70, 48, 40), .75 * na_or * passo(.80, .97, borda))
    return c * (1 + .06 * ruido(v, 90, 5))[:, None]


def mat(nome, cor=None, rug=.6, metal=0., vidro=False, emis=0, coat=0., pelo=False):
    m = bpy.data.materials.new(nome); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    if cor is None:
        a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Cor'
        m.node_tree.links.new(a.outputs[0], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*lin(cor), 1)
    b.inputs['Roughness'].default_value = rug
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if pelo:
        b.inputs['Sheen Weight'].default_value = .35
        b.inputs['Sheen Tint'].default_value = (1, .85, .65, 1)
        b.inputs['Sheen Roughness'].default_value = .4
    if emis:
        b.inputs['Emission Color'].default_value = (*lin(cor), 1); b.inputs['Emission Strength'].default_value = emis
    if vidro:
        b.inputs['Alpha'].default_value = .10; b.inputs['Roughness'].default_value = .03
    return m


def esfera(nome, c, r, m, seg=48, rotacao=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=c)
    o = bpy.context.object; o.name = nome; o.scale = r if hasattr(r, '__len__') else (r,) * 3
    if rotacao: o.rotation_euler = rotacao
    bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o


def olhar(o, d, eixo='-Y'):
    o.rotation_euler = Vector(d).to_track_quat(eixo, 'Y' if eixo == 'Z' else 'Z').to_euler()


def toro(nome, c, normal, R, r, m, esc=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=20, location=c)
    o = bpy.context.object; o.name = nome; o.scale = esc; olhar(o, normal, 'Z')
    bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o


def cilindro(nome, c, normal, r, h, m, chanfro=.006, v=64):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=v, location=c)
    o = bpy.context.object; o.name = nome; olhar(o, normal, 'Z')
    b = o.modifiers.new('b', 'BEVEL'); b.width = chanfro; b.segments = 3
    bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o


def construir(h):
    partes = {'corpo': [], 'traje': [], 'capacete': []}
    corpo, v = malha(f_corpo, (-.42, -.95, -.02), (.42, .70, 1.42), h, 'Pacoca_corpo')
    pintar(corpo, cor_pelo(v)); corpo.data.materials.append(mat('Pelo', rug=.75, pelo=True))
    partes['corpo'].append(corpo)
    preto = mat('Nariz', (34, 31, 35), .32, coat=.3)
    esclera, iris = mat('Esclera', (238, 232, 226), .15, coat=1), mat('Iris', (84, 44, 22), .12, coat=1)
    pupila, brilho = mat('Pupila', (6, 5, 6), .05, coat=1), mat('Brilho', (255, 255, 255), .2, emis=1.5)
    unha = mat('Unha', (26, 22, 22), .3)
    for s in (1, -1):
        c = OLHO * [s, 1, 1]
        d = Vector((s * .20, -1, .06)).normalized()
        partes['corpo'].append(esfera(f'Olho_{s}', c, R_OLHO * .97, esclera))
        partes['corpo'].append(esfera(f'Iris_{s}', Vector(c) + d * R_OLHO * .085, R_OLHO * .93, iris))
        partes['corpo'].append(esfera(f'Pupila_{s}', Vector(c) + d * R_OLHO * .33, R_OLHO * .72, pupila))
        b = Vector(c) + (d + Vector((-.28, 0, .30))).normalized() * R_OLHO * .98
        partes['corpo'].append(esfera(f'Brilho_{s}', b, R_OLHO * .19, brilho, 24))
        b2 = Vector(c) + (d + Vector((.26, 0, -.30))).normalized() * R_OLHO * .99
        partes['corpo'].append(esfera(f'Brilho2_{s}', b2, R_OLHO * .085, brilho, 24))
        for cy, e in ((-.437, 1.), (.305, .9)):
            for i, dx in enumerate((-.051, -.018, .018, .051)):
                y = cy + (.016 if i in (0, 3) else 0)
                partes['corpo'].append(esfera(f'Unha_{s}_{cy}_{i}', (s * (.18 + dx * e), y, .026), (.008, .019, .011), unha, 16, (.45, 0, 0)))
    # nariz largo, com narinas
    nz = lambda p: smax(smin(elip(p, (0, -.870, .826), (.076, .042, .048)), elip(sim(p), (.046, -.866, .814), (.036, .036, .033)), .02),
                        -caps(sim(p), (.032, -.918, .818), (.058, -.895, .806), .0145, .009), .008)
    o, _ = malha(nz, (-.1, -.95, .74), (.1, -.79, .90), h / 2, 'Nariz'); o.data.materials.append(preto); partes['corpo'].append(o)

    # ---------- coleira e medalha ----------
    couro, ouro = mat('Coleira', (196, 48, 44), .5), mat('Medalha', OURO, .28, 1.)
    n = Vector((0, -.80, .55)).normalized()
    partes['corpo'].append(toro('Coleira', (0, -.405, .655), n, .250, .022, couro, (1, .98, 1)))
    mc, md = Vector((0, -.596, .490)), Vector((0, -1, .18)).normalized()
    partes['corpo'].append(cilindro('Medalha', mc, md, .050, .014, ouro))
    partes['corpo'].append(toro('Medalha_aro', mc + md * .007, md, .041, .004, ouro))
    partes['corpo'].append(toro('Medalha_argola', mc + Vector((0, .002, .060)), (1, 0, 0), .014, .004, ouro))
    # patinha gravada
    esc = mat('Medalha_gravura', (120, 78, 20), .4, .8)
    u = Vector((0, .18, 1)).normalized()
    for dx, dz, r in ((0, -.009, .014), (-.019, .008, .0065), (-.007, .018, .007), (.007, .018, .007), (.019, .008, .0065)):
        partes['corpo'].append(esfera('Gravura', mc + md * .007 + Vector((dx, 0, 0)) + u * dz, (r, .003, r), esc, 20))

    # ---------- traje ----------
    col, v = malha(f_colete, (-.32, -.62, .18), (.32, .36, .90), h, 'Colete')
    c = np.tile(lin(AZUL), (len(v), 1))
    frente = -(v[:, 1] + .41) * .80 + (v[:, 2] - .70) * .55
    tras = v[:, 1] - .24 + .10 * (.5 - v[:, 2])
    def por(cor, m): c[:] = c * (1 - m[:, None]) + lin(cor) * m[:, None]
    e = h * .8
    por(AZUL_ESC, passo(.36 + e, .36 - e, v[:, 2]))
    por(CINZA, np.maximum(passo(-.074 - e, -.074 + e, frente), passo(-.070 - e, -.070 + e, tras)))
    por(LARANJA, np.maximum(passo(-.052 - e, -.052 + e, frente), passo(-.048 - e, -.048 + e, tras)))
    pintar(col, c); col.data.materials.append(mat('Tecido', rug=.55)); partes['traje'].append(col)
    cz, ae, la = mat('Metal_claro', CINZA, .35, .3), mat('Plastico_escuro', AZUL_ESC, .4), mat('Laranja', LARANJA, .45)
    luz = mat('Luz', (120, 226, 255), .3, emis=2.5)
    bpy.ops.mesh.primitive_cube_add(location=(0, .02, .785)); k = bpy.context.object
    k.scale = (.120, .150, .075); k.name = 'Mochila'; b = k.modifiers.new('b', 'BEVEL'); b.width = .035; b.segments = 6
    bpy.ops.object.shade_smooth(); k.data.materials.append(cz); partes['traje'].append(k)
    partes['traje'].append(cilindro('Mochila_luz', (0, -.02, .862), (0, 0, 1), .034, .012, luz))
    for s in (1, -1):
        partes['traje'].append(esfera('Propulsor', (s * .155, .05, .785), (.066, .160, .066), la))
        partes['traje'].append(cilindro('Bocal', (s * .155, .205, .785), (0, 1, 0), .050, .07, ae))
        # distintivo com a estrela da patrulha
        p0 = np.array([s * .5, -.09, .53])
        for _ in range(60):
            p0[0] -= s * float(f_tronco(p0[None])[0] - .020)
        nn = Vector((s, 0, .10)).normalized()
        partes['traje'].append(cilindro('Distintivo', p0, nn, .080, .014, cz))
        bm = bpy.data.meshes.new('Estrela'); pts = []
        for zc in (0, .006):
            for i in range(10):
                r, a = (.062 if i % 2 == 0 else .028), math.pi / 2 + i * math.pi / 5
                pts.append((r * math.cos(a), r * math.sin(a), zc))
        bm.from_pydata(pts, [], [tuple(range(9, -1, -1)), tuple(range(10, 20))] + [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)])
        e = bpy.data.objects.new('Estrela', bm); bpy.context.collection.objects.link(e)
        e.location = Vector(p0) + nn * .006; olhar(e, nn, 'Z'); e.rotation_euler = nn.to_track_quat('Z', 'Y').to_euler()
        e.data.materials.append(la); partes['traje'].append(e)
        # braceletes nas patas
        for (cx, cy, cz_), R, d0 in (((.180, -.298, .155), .083, (0, .05, 1)), ((.177, .472, .135), .066, (0, .30, 1))):
            b = cilindro('Bracelete', (s * cx, cy, cz_), d0, R, .070, mat('Bracelete', AZUL, .4, coat=.4), .018)
            f = cilindro('Bracelete_faixa', (s * cx, cy, cz_), d0, R + .005, .020, la, .006)
            partes['traje'] += [b, f]
    # capacete
    cap = esfera('Capacete_vidro', (0, -.60, .985), (.455, .455, .455), mat('Vidro', (190, 230, 255), .03, vidro=True), 96)
    partes['capacete'] += [cap]
    return partes


def cena(amostras, px):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.samples = amostras; s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = px; s.render.image_settings.file_format = 'PNG'
    s.view_settings.view_transform = 'Standard'; s.view_settings.exposure = -.45
    w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin((168, 160, 236)), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .8
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=60, location=(0, 0, 60)); ch = bpy.context.object; ch.name = 'Chao'
    bpy.ops.object.shade_smooth(); ch.data.materials.append(mat('Chao', (126, 104, 206), .9)); ch.visible_shadow = False
    for p in ('visible_diffuse', 'visible_glossy', 'visible_transmission'): setattr(ch, p, False)
    def area(loc, e, t, cor):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = t; l.color = cor
        o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, -.2, .6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area((-2.2, -3, 3.2), 330, 2.2, (1, .95, .88)); area((3, -2, 1.6), 130, 2.5, (.75, .86, 1)); area((1.2, 3, 2.8), 260, 1.5, (1, .86, .7))


def quintal():
    """Pequena cena para testar o estilo: o jardim que volta a crescer torto."""
    import random
    random.seed(7)
    fora = [o for o in bpy.data.objects if o.name.startswith('Chao')]
    for o in fora: bpy.data.objects.remove(o)
    w = bpy.context.scene.world.node_tree; bg = w.nodes['Background']
    g = w.nodes.new('ShaderNodeTexCoord'); sp = w.nodes.new('ShaderNodeSeparateXYZ'); rp = w.nodes.new('ShaderNodeValToRGB')
    w.links.new(g.outputs['Generated'], sp.inputs[0]); w.links.new(sp.outputs[2], rp.inputs[0]); w.links.new(rp.outputs[0], bg.inputs[0])
    rp.color_ramp.elements[0].position = .0; rp.color_ramp.elements[0].color = (*lin((255, 176, 150)), 1)
    rp.color_ramp.elements[1].position = .42; rp.color_ramp.elements[1].color = (*lin((70, 52, 170)), 1)
    e = rp.color_ramp.elements.new(.14); e.color = (*lin((226, 120, 196)), 1)
    bg.inputs[1].default_value = 1.05
    M = lambda n, c, r=.6, **k: mat(n, c, r, **k)
    grama, grama2, caule = M('Grama', (96, 190, 62), .8), M('Grama2', (58, 150, 66), .8), M('Caule', (72, 168, 72))
    petala = [M('P1', (255, 250, 240)), M('P2', (255, 120, 170)), M('P3', (255, 196, 60)), M('P4', (150, 110, 240))]
    miolo, terra, pedra = M('Miolo', (255, 190, 30)), M('Terra', (150, 92, 62), .9), M('Pedra', (170, 150, 210), .7)
    esfera('Planeta', (0, .05, -9.0), 9.0, grama, 192)
    z = lambda x, y: -9.0 + math.sqrt(9.0 ** 2 - x * x - (y - .05) ** 2)
    for x, y, r in ((-1.9, 3.2, .9), (2.3, 4.2, 1.2), (.3, 6.0, 1.5), (-4.2, 5.0, 1.4), (4.9, 3.6, 1.0)):
        esfera('Moita', (x, y, z(x, y) + .1), (r, r, r * .62), grama2)
    def flor(x, y, alt, R, m, inc):
        b = Vector((x, y, z(x, y))); t = b + Vector((inc * alt, 0, alt))
        cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = R * .09; cu.bevel_resolution = 6
        sp_ = cu.splines.new('BEZIER'); sp_.bezier_points.add(1)
        for p, co, hd in zip(sp_.bezier_points, (b, t), ((0, 0, alt * .5), (inc * alt * .6, 0, alt * .3))):
            p.co = co; p.handle_left = co - Vector(hd); p.handle_right = co + Vector(hd)
        o = bpy.data.objects.new('caule', cu); bpy.context.collection.objects.link(o); cu.materials.append(caule)
        n = Vector((inc * .5 - x * .05, -1, .38)).normalized(); qd = n.to_track_quat('Z', 'Y')
        for i in range(11):
            a = i * 2 * math.pi / 11
            pe = esfera('petala', t + qd @ Vector((math.cos(a) * R * .68, math.sin(a) * R * .68, 0)), (R * .44, R * .19, R * .07), m, 24)
            from mathutils import Matrix
            pe.rotation_euler = (qd.to_matrix() @ Matrix.Rotation(a, 3, 'Z')).to_euler()
        mi = esfera('miolo', t + n * R * .05, (R * .36, R * .36, R * .2), miolo, 32); mi.rotation_euler = qd.to_euler()
        for l in (-1, 1):
            f = esfera('folha', b.lerp(t, .35) + Vector((l * R * .42, 0, 0)), (R * .42, R * .16, R * .06), caule, 24); f.rotation_euler = (0, -l * .5, l * .3)
    flor(-1.55, 1.7, 2.1, .78, petala[0], -.10); flor(1.75, 2.3, 1.75, .66, petala[1], .14)
    flor(3.0, 3.4, 2.9, .85, petala[2], .08); flor(-3.3, 3.3, 2.5, .80, petala[3], -.06); flor(.35, 4.6, 2.5, .7, petala[1], .1)
    for x, y, a in ((1.25, .9, .30), (-1.25, .5, .24), (-2.3, 1.3, .34), (2.35, 1.0, .26)):   # cogumelos
        zz = z(x, y); cilindro('pe', (x, y, zz + a * .4), (0, 0, 1), a * .28, a * .9, petala[0], a * .1)
        esfera('chapeu', (x, y, zz + a * .85), (a * .75, a * .75, a * .5), petala[1 if a > .25 else 3], 48)
    for i in range(170):                                                                     # tufos
        x, y = random.uniform(-3.4, 3.4), random.uniform(-2.2, 3.5)
        if abs(x) < .5 and -1.2 < y < 1.0: continue
        h_ = random.uniform(.05, .10)
        bpy.ops.mesh.primitive_cone_add(radius1=h_ * .42, depth=h_, vertices=10, location=(x, y, z(x, y) + h_ * .4)); o = bpy.context.object
        o.rotation_euler = (random.uniform(-.4, .4), random.uniform(-.4, .4), 0); bpy.ops.object.shade_smooth(); o.data.materials.append(random.choice((grama, grama2, caule)))
    pl = esfera('Lua', (-6.5, 26, 9.6), 2.3, M('Lua', (255, 150, 110), .8), 96); pl.visible_shadow = False
    toro('Anel', (-6.5, 26, 9.6), (.35, -.35, 1), 3.5, .16, M('Anel', (255, 226, 160), .6, emis=.3), (1, 1, .25))
    br = M('Estrelinha', (255, 250, 230), .5, emis=4)
    for i in range(70): esfera('e', (random.uniform(-17, 17), 30, random.uniform(5, 17)), random.uniform(.02, .07), br, 8)
    for x, y, zz in ((-.95, -.35, .55), (-.62, -.9, .30), (.95, -.25, .75), (.72, .3, 1.15)):  # biscoitos estelares
        biscoito((x, y, zz), M('Biscoito', (255, 190, 70), .35, coat=.5))


def biscoito(c, m):
    bpy.ops.mesh.primitive_circle_add(vertices=10, radius=1, fill_type='NGON', location=c); o = bpy.context.object
    for i, v in enumerate(o.data.vertices):
        v.co = v.co.normalized() * (.105 if i % 2 == 0 else .062)
    o.rotation_euler = (math.pi / 2, 0, .35)
    a = o.modifiers.new('s', 'SOLIDIFY'); a.thickness = .05; a.offset = 0
    b = o.modifiers.new('b', 'BEVEL'); b.width = .02; b.segments = 5
    bpy.ops.object.shade_smooth(); o.data.materials.append(m)


VISTAS = {  # posição da câmera, alvo, lente, traje, capacete
    'frente': ((0, -5.2, .95), (0, 0, .70), 85, 0, 0), 'lado': ((-5.4, -.08, .85), (0, -.08, .70), 85, 0, 0),
    'tras': ((2.2, 4.6, 1.5), (0, 0, .68), 85, 0, 0), 'rosto': ((-.95, -3.3, 1.25), (0, -.6, .92), 95, 0, 0),
    'heroi': ((-2.7, -4.3, 1.15), (0, -.1, .70), 85, 1, 0), 'traje_lado': ((-5.4, -.08, .95), (0, -.08, .72), 85, 1, 0),
    'capacete': ((-2.7, -4.3, 1.15), (0, -.12, .75), 78, 1, 1),
    'quintal': ((-1.75, -4.3, .78), (.12, 0, .86), 62, 1, 0),
}


def main():
    a = sys.argv[1:]; rapido = '--rapido' in a; glb = '--glb' in a; a = [x for x in a if not x.startswith('--')]
    saida, vistas = a[0], a[1:] or list(VISTAS)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    partes = construir(.011 if rapido else .0065)
    if glb:
        bpy.ops.object.select_all(action='DESELECT')
        for o in partes['corpo'] + partes['traje']: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=saida + '/pacoca.glb', use_selection=True, export_apply=True, export_vertex_color='ACTIVE')
    cena(24 if rapido else 48, (560, 560) if rapido else (1200, 1200))
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(cam); bpy.context.scene.camera = cam
    for n in vistas:
        if n == 'quintal': quintal()
        pos, alvo, lente, tr, cp = VISTAS[n]
        for o in partes['traje']: o.hide_render = not tr
        for o in partes['capacete']: o.hide_render = not cp
        cam.location = pos; cam.data.lens = lente
        cam.rotation_euler = (Vector(alvo) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.scene.render.filepath = f'{saida}/{n}.png'; bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
