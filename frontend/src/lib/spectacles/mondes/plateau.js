// 1.79 : le plateau des habillages tout en 3D : ciel, sol, lampes, décor d'un « monde » et sa matière (des milliers d'objets semblables qui
// forment drapeaux, chiffres et points). Rien ici ne connaît la soirée (regie.js) ; tout ne dépend que du temps donné.
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js'
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js'
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import { Reflector } from 'three/examples/jsm/objects/Reflector.js'
import { THREE, PI, min, NMAX, TAU, mix, floor, R2, R1, R3, R4, cos, sin, cl, max, pow } from '../outils.js'
export const GLSL = `
float h1(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n2(p);p=p*2.03+7.1;a*=.5;}return s;}
float etoiles(vec2 p,float d){vec2 g=floor(p),f=fract(p)-.5;float r=h1(g);vec2 o=vec2(h1(g+3.),h1(g+9.))-.5;return step(1.-d,r)*smoothstep(.09,.0,length(f-o*.7));}
float bokeh(vec2 p,float d,float r){vec2 g=floor(p),f=fract(p)-.5;float k=h1(g);vec2 o=(vec2(h1(g+3.),h1(g+9.))-.5)*.5;float l=length(f-o);return step(1.-d,k)*smoothstep(r,r*.86,l)*(.35+.65*smoothstep(r*.55,r,l));}
`
export const Plateau = class {
  constructor(toile, options = {}) {
    const r = (this.r = new THREE.WebGLRenderer({ canvas: toile, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }))
    r.toneMapping = THREE.ACESFilmicToneMapping
    this.L = options.largeur || 1280
    this.H = (this.L * 9) / 16
    r.setPixelRatio(1)
    r.setSize(this.L, this.H, false)
    const pm = new THREE.PMREMGenerator(r)
    this.env = pm.fromScene(new RoomEnvironment(), 0.04).texture
    this.cam = new THREE.PerspectiveCamera(40, 16 / 9, 0.1, 400)
    this.scene = new THREE.Scene()
    this.comp = new EffectComposer(r, new THREE.WebGLRenderTarget(this.L, this.H, { type: THREE.HalfFloatType, samples: options.samples ?? 4 }))
    this.passe = new RenderPass(this.scene, this.cam)
    this.comp.addPass(this.passe)
    this.bloom = new UnrealBloomPass(new THREE.Vector2(this.L / 2, this.H / 2), 0.5, 0.5, 0.8)
    this.comp.addPass(this.bloom)
    this.comp.addPass(new OutputPass())
    this.fin = new ShaderPass({
      uniforms: { tDiffuse: { value: null }, uN: { value: 0 }, uV: { value: 0.55 }, uT: { value: 0 }, uG: { value: 0.03 }, uS: { value: 0 } },
      vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: `varying vec2 v;uniform sampler2D tDiffuse;uniform float uN,uV,uT,uG,uS;
      float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
      void main(){vec3 c=texture2D(tDiffuse,v).rgb;vec2 d=v-.5;c*=1.-uV*dot(d,d)*vec3(1.);
      float g=dot(c,vec3(.3,.59,.11));c=max(mix(vec3(g),c,1.16),0.);c=mix(c,c*c*(3.-2.*c),.38);c=mix(c,vec3(g)*vec3(1.12,.98,.78),uS);c+=(h(v+fract(uT))-.5)*uG;gl_FragColor=vec4(c*(1.-uN),1.);}`,
    })
    this.comp.addPass(this.fin)
    this.reflets = options.reflets !== false
  }
  /** Tout rendre à la carte graphique. */
  detruire() {
    this.vider()
    for (const c of this.comp.passes) c.dispose?.()
    this.comp.dispose()
    this.env.dispose()
    this.r.dispose()
    this.r.forceContextLoss?.()
  }
  taille(L) {
    if (this.L === L) return
    this.L = L
    this.H = Math.round((L * 9) / 16)
    this.r.setSize(this.L, this.H, false)
    this.comp.setSize(this.L, this.H)
    this.bloom.setSize(this.L / 2, this.H / 2)
  }
  vider() {
    this.scene.traverse((o) => {
      if (o.geometry) o.geometry.dispose()
      if (o.dispose && o.isInstancedMesh) o.dispose()
      if (o.isReflector) o.dispose()
      const l = o.material ? [].concat(o.material) : []
      l.forEach((m) => {
        if (m.map && !m.map.garder) m.map.dispose()
        m.dispose()
      })
    })
    this.scene.clear()
  }
  charger(W) {
    this.vider()
    this.W = W
    const s = this.scene
    s.environment = this.env
    s.environmentIntensity = W.env ?? 0.35
    s.fog = new THREE.FogExp2(W.brume || W.pal[0], W.densite ?? 0.012)
    this.r.toneMappingExposure = (W.expo ?? 1) * 0.82
    this.bloom.strength = (W.halo ?? 0.5) * 0.42
    this.bloom.radius = 0.35
    this.bloom.threshold = W.seuil ?? 1
    this.fin.uniforms.uG.value = W.grain ?? 0.012
    this.ciel = new THREE.Mesh(
      new THREE.SphereGeometry(180, 48, 32),
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        fog: false,
        uniforms: {
          t: { value: 0 },
          e: { value: 0.5 },
          k: { value: new THREE.Color() },
          a: { value: new THREE.Color(W.pal[0]) },
          b: { value: new THREE.Color(W.pal[1]) },
          c: { value: new THREE.Color(W.pal[2]) },
          d: { value: new THREE.Color(W.pal[3]) },
        },
        vertexShader: 'varying vec3 q;void main(){q=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
        fragmentShader: `varying vec3 q;uniform float t,e;uniform vec3 k,a,b,c,d;${GLSL}
      vec3 fond(vec3 p,vec2 u){${W.ciel || 'return mix(b*.35,a,smoothstep(-.05,.6,p.y));'}}
      void main(){vec3 p=normalize(q);vec2 u=vec2(atan(p.x,-p.z),asin(p.y));gl_FragColor=vec4(max(fond(p,u),0.),1.);}`,
      }),
    )
    this.ciel.renderOrder = -10
    s.add(this.ciel)
    this.face = new THREE.DirectionalLight(W.cle || '#fff2df', W.cleI ?? 1.6)
    this.face.position.set(...(W.cleP || [-8, 16, 18]))
    s.add(this.face)
    this.contre = new THREE.DirectionalLight(W.pal[2], W.contreI ?? 1.5)
    this.contre.position.set(6, 12, -16)
    s.add(this.contre)
    this.p1 = new THREE.PointLight(W.pal[2], 260, 60, 1.7)
    this.p2 = new THREE.PointLight(W.pal[3], 260, 60, 1.7)
    this.p1.position.set(-13, 5, 6)
    this.p2.position.set(13, 5, 6)
    s.add(this.p1, this.p2)
    this.sol = null
    const S3 = W.sol
    if (S3) {
      const g = S3.rond ? new THREE.CircleGeometry(S3.rond, 72) : new THREE.PlaneGeometry(S3.l || 160, S3.p || 120, 1, 1)
      if (this.reflets && S3.miroir) {
        const m = (this.sol = new Reflector(g, {
          textureWidth: 960,
          textureHeight: 540,
          clipBias: 3e-3,
          multisample: 0,
          shader: {
            uniforms: {
              color: { value: null },
              tDiffuse: { value: null },
              textureMatrix: { value: null },
              t: { value: 0 },
              f: { value: S3.miroir },
              o: { value: S3.onde || 0 },
              base: { value: new THREE.Color(S3.c || '#050507') },
              brume: { value: new THREE.Color(W.brume || W.pal[0]) },
              dens: { value: W.densite ?? 0.012 },
            },
            vertexShader:
              'uniform mat4 textureMatrix;varying vec4 w;varying vec3 m;varying float z;void main(){w=textureMatrix*vec4(position,1.);m=(modelMatrix*vec4(position,1.)).xyz;vec4 p=modelViewMatrix*vec4(position,1.);z=-p.z;gl_Position=projectionMatrix*p;}',
            fragmentShader: `uniform sampler2D tDiffuse;uniform float t,f,o,dens;uniform vec3 base,brume;varying vec4 w;varying vec3 m;varying float z;${GLSL}
          void main(){vec2 q=m.xz;vec4 u=w;vec2 r=vec2(n2(q*1.3+t*.7)-.5,n2(q*1.3-t*.6+9.)-.5)+.5*vec2(n2(q*4.+t)-.5,n2(q*4.-t)-.5);u.xy+=r*o*u.w*.12;
          vec3 c=texture2DProj(tDiffuse,u).rgb*.34;float fl=.004+.006*z*.05;for(int i=1;i<4;i++){float k=float(i);c+=texture2DProj(tDiffuse,u+vec4(0.,fl*k*u.w,0.,0.)).rgb*.11;c+=texture2DProj(tDiffuse,u-vec4(0.,fl*k*u.w,0.,0.)).rgb*.11;}
          vec3 b=base;{${S3.motif || ''}}
          c=min(c,vec3(1.6))*f+b;c=mix(c,brume,1.-exp(-dens*dens*z*z));gl_FragColor=vec4(c,1.-smoothstep(34.,72.,z));}`,
          },
        }))
        m.material.transparent = true
        m.material.depthWrite = false
        m.renderOrder = -5
      } else this.sol = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: S3.c || '#0a0a0c', roughness: 0.5, metalness: 0.2 }))
      this.sol.rotation.x = -PI / 2
      this.sol.position.set(0, S3.y || 0, S3.z || 0)
      s.add(this.sol)
    }
    this.fais = []
    const rig = W.rig || []
    const gc = new THREE.CylinderGeometry(0.05, 1, 1, 28, 1, true)
    gc.translate(0, -0.5, 0)
    for (const f of rig) {
      const u = { c: { value: new THREE.Color(f.c || W.pal[2]) }, i: { value: 1 } }
      const m = new THREE.Mesh(
        gc,
        new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
          blending: THREE.AdditiveBlending,
          uniforms: u,
          vertexShader:
            'varying float y;varying float n;varying vec3 w;void main(){y=-position.y;vec3 N=normalize(normalMatrix*vec3(position.x,0.,position.z));vec4 p=modelViewMatrix*vec4(position,1.);n=abs(dot(N,normalize(-p.xyz)));w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*p;}',
          fragmentShader:
            'uniform vec3 c;uniform float i;varying float y;varying float n;varying vec3 w;void main(){float a=pow(clamp(n,0.,1.),2.2)*pow(clamp(1.-y,0.,1.),1.6)*smoothstep(0.,.02,y);a*=.8+.2*sin(w.x*.9+w.y*1.3);gl_FragColor=vec4(c*a*i,a*i);}',
        }),
      )
      m.position.set(...f.p)
      m.f = f
      m.frustumCulled = false
      s.add(m)
      this.fais.push(m)
      const tete = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 8), new THREE.MeshBasicMaterial({ color: f.c || W.pal[2], fog: false }))
      tete.position.copy(m.position)
      s.add(tete)
      m.tete = tete
    }
    const N = (this.N = min(W.N || 3600, NMAX)),
      M = W.mat || {}
    const mat = new THREE.MeshPhysicalMaterial({
      color: '#fff',
      metalness: M.metal ?? 0.1,
      roughness: M.rough ?? 0.5,
      envMapIntensity: M.env ?? 1.4,
      clearcoat: M.vernis || 0,
      side: M.double ? THREE.DoubleSide : THREE.FrontSide,
      transparent: !!M.alpha,
      opacity: M.alpha || 1,
      flatShading: !!M.facettes,
    })
    this.lueur = { value: M.lueur ?? 0.3 }
    mat.onBeforeCompile = (sh) => {
      sh.uniforms.uL = this.lueur
      sh.fragmentShader = 'uniform float uL;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*uL;')
    }
    const geo = W.geo(this)
    this.im = new THREE.InstancedMesh(geo, mat, N)
    this.im.frustumCulled = false
    this.im.instanceMatrix.setUsage(THREE.DynamicDrawUsage)
    this.im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3)
    s.add(this.im)
    // un voile sombre derrière les lettres : elles se lisent sur n'importe quel décor
    this.voile = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: '#000', alphaMap: this.tacheVoile(), transparent: true, opacity: 0, depthWrite: false, fog: false, toneMapped: false }))
    this.voile.renderOrder = -1
    s.add(this.voile)
    this.ox = {}
    this.oy = {}
    this.decor = new THREE.Group()
    s.add(this.decor)
    this.maj = W.decor(this.boite(), this) || (() => {})
    this.cadres = []
    this.gCadre = this.geoCadre(W.cadre)
    this.groupeCadres = new THREE.Group()
    s.add(this.groupeCadres)
  }
  // Fabrique du décor : matériaux réalistes, volumes, répétitions
  boite() {
    const g = this.decor,
      P3 = this
    const K = {
      g: g,
      P: P3,
      THREE: THREE,
      m: (c, o = {}) =>
        new THREE.MeshStandardMaterial({
          color: c,
          metalness: o.metal ?? 0,
          roughness: o.rough ?? 0.7,
          emissive: o.em || '#000',
          emissiveIntensity: o.emI ?? 1,
          map: o.map || null,
          emissiveMap: o.emMap || null,
          transparent: o.alpha != null,
          opacity: o.alpha ?? 1,
          side: o.double ? THREE.DoubleSide : THREE.FrontSide,
          flatShading: !!o.facettes,
          depthWrite: o.alpha == null || !!o.prof,
          bumpMap: o.bump || null,
          bumpScale: o.bumpS ?? 1,
        }),
      lum: (c, i = 1.5, o = {}) =>
        new THREE.MeshBasicMaterial({
          color: new THREE.Color(c).multiplyScalar(i),
          map: o.map || null,
          transparent: o.alpha != null,
          opacity: o.alpha ?? 1,
          side: THREE.DoubleSide,
          blending: o.add ? THREE.AdditiveBlending : THREE.NormalBlending,
          depthWrite: !o.add,
          fog: o.fog !== false,
        }),
      mets: (geo, mat, x = 0, y = 0, z = 0, r = [0, 0, 0], s = 1, dans = g) => {
        const o = new THREE.Mesh(geo, mat)
        o.position.set(x, y, z)
        o.rotation.set(...r)
        Array.isArray(s) ? o.scale.set(...s) : o.scale.setScalar(s)
        dans.add(o)
        return o
      },
      cube: (l, h, p) => new THREE.BoxGeometry(l, h, p),
      cyl: (a, b, h, n = 32, o = false) => new THREE.CylinderGeometry(a, b, h, n, 1, o),
      boule: (r, n = 32) => new THREE.SphereGeometry(r, n, n / 2),
      tore: (r, e, n = 64, a = TAU) => new THREE.TorusGeometry(r, e, 12, n, a),
      plan: (l, h, a = 1, b = 1) => new THREE.PlaneGeometry(l, h, a, b),
      tour: (pts, n = 48) =>
        new THREE.LatheGeometry(
          pts.map((p) => new THREE.Vector2(p[0], p[1])),
          n,
        ),
      tube: (pts, r, n = 80, f = false) =>
        new THREE.TubeGeometry(
          new THREE.CatmullRomCurve3(
            pts.map((p) => new THREE.Vector3(...p)),
            f,
          ),
          n,
          r,
          8,
          f,
        ),
      extr: (dessin, e, b = 0.04) => {
        const sh = new THREE.Shape()
        dessin(sh)
        return new THREE.ExtrudeGeometry(sh, { depth: e, bevelEnabled: b > 0, bevelSize: b, bevelThickness: b, bevelSegments: 2, curveSegments: 24 })
      },
      // n copies : fn(i) rend [x,y,z, rx,ry,rz, sx,sy,sz, couleur]
      semis: (geo, mat, n, fn, dans = g) => {
        const o = new THREE.InstancedMesh(geo, mat, n),
          d = new THREE.Object3D(),
          c = new THREE.Color()
        o.frustumCulled = false
        o.poser = (f) => {
          for (let i = 0; i < n; i++) {
            const v = f(i)
            d.position.set(v[0], v[1], v[2])
            d.rotation.set(v[3] || 0, v[4] || 0, v[5] || 0)
            const s = v[6] ?? 1
            d.scale.set(s, v[7] ?? s, v[8] ?? s)
            d.updateMatrix()
            o.setMatrixAt(i, d.matrix)
            if (v[9]) {
              c.set(v[9])
              if (v[10]) c.multiplyScalar(v[10])
              o.setColorAt(i, c)
            }
          }
          o.instanceMatrix.needsUpdate = true
          if (o.instanceColor) o.instanceColor.needsUpdate = true
        }
        o.poser(fn)
        dans.add(o)
        return o
      },
      tex: (l, h, dessin, rep) => {
        const c = document.createElement('canvas')
        c.width = l
        c.height = h
        dessin(c.getContext('2d'), l, h)
        const t = new THREE.CanvasTexture(c)
        t.colorSpace = THREE.SRGBColorSpace
        t.anisotropy = 4
        if (rep) {
          t.wrapS = t.wrapT = THREE.RepeatWrapping
          t.repeat.set(...rep)
        }
        return t
      },
      grp: (x = 0, y = 0, z = 0, dans = g) => {
        const o = new THREE.Group()
        o.position.set(x, y, z)
        dans.add(o)
        return o
      },
      halo: (c, x, y, z, s, i = 1, dans = g) => {
        const o = new THREE.Sprite(
          new THREE.SpriteMaterial({ map: P3.tacheHalo(), color: new THREE.Color(c).multiplyScalar(i), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false }),
        )
        o.position.set(x, y, z)
        o.scale.setScalar(s)
        dans.add(o)
        return o
      },
      // Public dans la salle : silhouettes en contre-jour
      foule: (n, x0, x1, z0, z1, y, c = '#050507', pente = 0) =>
        K.semis(
          K.extr(
            (s) => {
              s.moveTo(-0.5, -1.4)
              s.quadraticCurveTo(-0.55, -0.45, -0.18, -0.35)
              s.quadraticCurveTo(-0.3, 0.3, 0, 0.32)
              s.quadraticCurveTo(0.3, 0.3, 0.18, -0.35)
              s.quadraticCurveTo(0.55, -0.45, 0.5, -1.4)
            },
            0.1,
            0,
          ),
          K.m(c, { rough: 1 }),
          n,
          (i) => {
            const z = mix(z0, z1, floor(R2[i] * 6) / 6)
            return [mix(x0, x1, R1[i]), y + R3[i] * 0.3 + (z0 - z) * pente, z, 0, 0, 0, 0.9 + R4[i] * 0.2]
          },
        ),
    }
    return K
  }
  tacheVoile() {
    if (this._v2) return this._v2
    const c = document.createElement('canvas')
    c.width = 128
    c.height = 64
    const x = c.getContext('2d')
    x.fillRect(0, 0, 128, 64)
    x.filter = 'blur(8px)'
    x.fillStyle = '#fff'
    x.fillRect(22, 18, 84, 28)
    return (this._v2 = new THREE.CanvasTexture(c))
  }
  tacheHalo() {
    if (!this._h) {
      const c = document.createElement('canvas')
      c.width = c.height = 128
      const x = c.getContext('2d'),
        g = x.createRadialGradient(64, 64, 0, 64, 64, 64)
      g.addColorStop(0, 'rgba(255,255,255,1)')
      g.addColorStop(0.25, 'rgba(255,255,255,.35)')
      g.addColorStop(1, 'rgba(255,255,255,0)')
      x.fillStyle = g
      x.fillRect(0, 0, 128, 128)
      this._h = new THREE.CanvasTexture(c)
      this._h.garder = true
    }
    return this._h
  }
  geoCadre(C) {
    const f = C.f || (() => 1),
      n = C.n || 96,
      pts = []
    for (let i = 0; i < n; i++) {
      const a = (i / n) * TAU + (C.o || 0),
        r = f(a)
      pts.push(new THREE.Vector2(cos(a) * r * (C.lx || 1), sin(a) * r * (C.ly || 1)))
    }
    const sh = new THREE.Shape(pts),
      g = new THREE.ShapeGeometry(sh),
      p = g.attributes.position,
      uv = g.attributes.uv
    for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) * 0.5 + 0.5, p.getY(i) * 0.5 + 0.5)
    const ext = new THREE.Shape(pts.map((v) => v.clone().multiplyScalar(1 + (C.e ?? 0.1))))
    ext.holes.push(new THREE.Path(pts.slice().reverse()))
    return { photo: g, bord: new THREE.ExtrudeGeometry(ext, { depth: C.p ?? 0.12, bevelEnabled: true, bevelSize: 0.015, bevelThickness: 0.02, bevelSegments: 2 }) }
  }
  // liste : { tex, x, y, z, s, ry, rz, a (0..1) }
  poserCadres(liste) {
    const C = this.W.cadre
    while (this.cadres.length < liste.length) {
      const g = new THREE.Group(),
        a = new THREE.Mesh(this.gCadre.photo, new THREE.MeshBasicMaterial({ toneMapped: false, fog: false })),
        b = new THREE.Mesh(
          this.gCadre.bord,
          new THREE.MeshStandardMaterial({ color: C.c || '#ccc', metalness: C.metal ?? 0.8, roughness: C.rough ?? 0.3, emissive: C.em || '#000', emissiveIntensity: C.emI ?? 1 }),
        )
      b.position.z = -0.06
      a.position.z = 0.05
      g.add(a, b)
      g.a = a
      g.b = b
      this.groupeCadres.add(g)
      this.cadres.push(g)
    }
    this.cadres.forEach((g, i) => {
      const l = liste[i]
      g.visible = !!l && l.a > 4e-3
      if (!g.visible) return
      g.position.set(l.x, l.y, l.z)
      g.rotation.set(l.rx || 0, l.ry || 0, l.rz || 0)
      const s = l.s * l.a
      g.scale.set(s, s, s)
      if (l.face !== false) g.quaternion.premultiply(this.cam.quaternion)
      if (g.a.material.map !== l.tex) {
        g.a.material.map = l.tex
        g.a.material.needsUpdate = true
      }
      g.a.material.color.setScalar(l.lum ?? 1)
    })
  }
  // Une image : forme de départ, forme d'arrivée, avancement
  matiere(E, t) {
    const W = this.W,
      N = this.N,
      im = this.im,
      me = im.instanceMatrix.array,
      ce = im.instanceColor.array,
      a = this.ox,
      b = this.oy,
      d = E.dur || 1,
      st = E.etal ?? 0.45,
      vol = W.vol,
      av = E.avant,
      ap = E.forme,
      p0 = (t - E.t0) / d
    const sc = W.taille || 1,
      fige = E.fige,
      ti = fige != null ? fige : t
    for (let i = 0; i < N; i++) {
      a.x = a.y = a.z = a.rx = a.ry = a.rz = 0
      a.s = 1
      a.r = a.g = a.b = 1
      a.k = 1
      let p = 1
      if (p0 < 1 + 1e-6) p = cl((p0 - W.retard(i, R1, R2, R3) * st) / (1 - st))
      if (p <= 0) av(i, ti, a)
      else if (p >= 1) ap(i, ti, a)
      else {
        av(i, ti, a)
        b.x = b.y = b.z = b.rx = b.ry = b.rz = 0
        b.s = 1
        b.r = b.g = b.b = 1
        ap(i, ti, b)
        vol(p, i, a, b, ti)
      }
      if (E.eclat >= 0 && E.eclat < 2.2) W.eclat(i, E.eclat, a, E.ancre)
      const s = a.s * sc,
        j = i * 16,
        k = i * 3,
        cx = cos(a.rx),
        sx = sin(a.rx),
        cy = cos(a.ry),
        sy = sin(a.ry),
        cz = cos(a.rz),
        sz = sin(a.rz)
      me[j] = cy * cz * s
      me[j + 1] = (cx * sz + sx * sy * cz) * s
      me[j + 2] = (sx * sz - cx * sy * cz) * s
      me[j + 3] = 0
      me[j + 4] = -cy * sz * s
      me[j + 5] = (cx * cz - sx * sy * sz) * s
      me[j + 6] = (sx * cz + cx * sy * sz) * s
      me[j + 7] = 0
      me[j + 8] = sy * s
      me[j + 9] = -sx * cy * s
      me[j + 10] = cx * cy * s
      me[j + 11] = 0
      me[j + 12] = a.x
      me[j + 13] = a.y
      me[j + 14] = a.z
      me[j + 15] = 1
      ce[k] = a.r
      ce[k + 1] = a.g
      ce[k + 2] = a.b
    }
    im.instanceMatrix.needsUpdate = true
    im.instanceColor.needsUpdate = true
  }
  rendre(E, t) {
    const W = this.W,
      A = E.ancre,
      c = E.cam,
      q = E.q
    const az = c[0] + c[3] * (q - 0.5),
      el = c[1] + c[4] * (q - 0.5),
      di = c[2] + c[5] * (q - 0.5)
    this.cam.fov = c[6] || 40
    this.cam.position.set(A[0] + sin(az) * cos(el) * di, max(A[1] + sin(el) * di, W.sol ? (W.sol.y || 0) + 0.35 : -99), A[2] + cos(az) * cos(el) * di)
    this.cam.up.set(sin(E.roulis || 0), cos(E.roulis || 0), 0)
    if (el > 1.4) this.cam.up.set(0, 0, -1)
    this.cam.lookAt(A[0], A[1], A[2])
    const vx = -E.vue[0],
      vy = E.vue[1]
    this.cam.setViewOffset(1920, 1080, vx * 1920, vy * 1080, 1920, 1080)
    this.cam.updateProjectionMatrix()
    this.cam.updateMatrixWorld()
    if (E.pos && E.m === 12) {
      const o = this.projeter(...E.pos),
        dx = cl(o.x, 830, 1640) - o.x,
        dy = cl(o.y, 250, 800) - o.y
      if (dx || dy) {
        this.cam.setViewOffset(1920, 1080, vx * 1920 - dx, vy * 1080 - dy, 1920, 1080)
        this.cam.updateProjectionMatrix()
        this.cam.updateMatrixWorld()
      }
    }
    const vo = E.voile || 0
    this.voile.visible = vo > 0.01
    if (vo > 0.01) {
      this.voile.material.opacity = vo
      this.voile.quaternion.copy(this.cam.quaternion)
      const q = (this._q ||= new THREE.Vector3()).copy(this.cam.position).sub(this.voile.position.set(A[0], A[1], A[2]))
      this.voile.position.addScaledVector(q.normalize(), -E.voileR)
      this.voile.scale.set(E.voileL * 2.9, E.voileH * 3.6, 1)
    }
    const u = this.ciel.material.uniforms
    u.t.value = t
    u.e.value = E.e
    u.k.value.copy(E.kC)
    this.matiere(E, t)
    this.lueur.value = (W.mat?.lueur ?? 0.3) * (E.lueur ?? 1)
    this.maj(t, E.m, E)
    const e = E.e
    this.contre.color.set(W.pal[2]).lerp(E.kC, E.kP)
    this.p1.color.set(W.pal[2]).lerp(E.kC, E.kP)
    this.p2.color.set(W.pal[3]).lerp(E.k2, E.kP)
    const pi = (W.pI ?? 1) * (14 + 62 * e)
    this.p1.intensity = pi
    this.p2.intensity = pi
    this.face.intensity = (W.cleI ?? 1.6) * (0.35 + 0.65 * min(1, e + 0.25)) * (1 - E.noir * 0.9)
    this.fais.forEach((m, i) => {
      const f = m.f,
        v = (f.v || 0.35) ,
        ph = i * (f.d ?? 0.7)
      const bal = f.bal ?? 0.45
      const rx = (f.r?.[0] || 0) + sin(t * v + ph) * bal * 0.5,
        rz = (f.r?.[1] || 0) + cos(t * v * 0.8 + ph) * bal
      m.rotation.set(rx, 0, rz)
      const L = f.l || 26,
        w = f.w || 2.6
      m.scale.set(w, L, w)
      const k = (f.i || 0.5) * pow(e, 1.25) * 0.95 * (0.75 + 0.25 * sin(t * 1.9 + ph * 2)) * (1 - E.noir)
      m.material.uniforms.i.value = k
      m.material.uniforms.c.value.set(f.c || (i % 2 ? W.pal[3] : W.pal[2])).lerp(i % 2 ? E.k2 : E.kC, E.kP)
      m.tete.material.color.copy(m.material.uniforms.c.value).multiplyScalar(0.6 + 2.2 * k)
    })
    if (this.sol?.material.uniforms?.t) this.sol.material.uniforms.t.value = t
    this.fin.uniforms.uN.value = E.noir * 0.985
    this.fin.uniforms.uT.value = t
    this.fin.uniforms.uS.value = E.sepia || 0
    this.poserCadres(E.cadres)
    if (!this.muet) this.comp.render()
  }
  projeter(x, y, z, o = {}) {
    const v = (this._v ||= new THREE.Vector3()).set(x, y, z).project(this.cam)
    o.x = (v.x * 0.5 + 0.5) * 1920
    o.y = (-v.y * 0.5 + 0.5) * 1080
    o.z = v.z
    return o
  }
}
