// Surface shaders of the character. One vertex program, one fragment program with a variant per surface kind.
import * as THREE from '../vendor/three.module.js';

/** Uniforms shared by every material; the app writes them once per frame. */
export const U = {
  uL: { value: new THREE.Vector3(0.4, 0.75, 0.6).normalize() },
  uKey: { value: new THREE.Color(1, 1, 1) },
  uAmb: { value: new THREE.Color(1, 1, 1) },
  uRimDir: { value: new THREE.Vector3(-0.6, 0.35, -0.7).normalize() },
  uRimCol: { value: new THREE.Color(0.5, 0.5, 0.55) },
  uFill: { value: new THREE.Color(0, 0, 0) },
  uShadow: { value: null }, uShadowM: { value: new THREE.Matrix4() }, uShadowR: { value: 0.003 },
  uHairSh: { value: null }, uHairShM: { value: new THREE.Matrix4() }, uHairShR: { value: 0.0016 },
  uShadowOn: { value: 1 }, uFar: { value: 0 }, uCuff: { value: .014 },
  uWear: { value: new THREE.Vector3(1, 1, 1) },          // hoodie, shorts, hair
  uMode: { value: 0 },                                     // 0 lit, 1 albedo, 2 normal, 3 ORM, 4 AO, 5 depth, 6 clay
  uDetail: { value: 1 },
  uRes: { value: new THREE.Vector2(1, 1) },
  uDepthR: { value: new THREE.Vector2(1, 4) },
  uHeadM: { value: new THREE.Matrix4() },
  uHem: { value: new THREE.Vector4(0, 0, .08, -.08) },
  uArm: { value: new THREE.Vector2(0, 0) },              // how far her left and right arm are raised, 0..1
};

/** lifted thighs under the hoodie: how far its hem has to ride up on her left and right (uHem.xy) and where along x (uHem.zw) */
const HEM_FN = /* glsl */`uniform vec4 uHem;
float hemLift(vec3 p){ vec2 d = (vec2(p.x) - uHem.zw) * vec2(1., -1.), w = 1. - smoothstep(vec2(.04), mix(vec2(.24), vec2(.15), step(0., d)), abs(d)); w *= uHem.xy; return max(w.x, w.y) * smoothstep(-.080, .050, p.z); }`;

const VERT = /* glsl */`
#include <common>
#include <skinning_pars_vertex>
#include <morphtarget_pars_vertex>
#ifdef HAS_AO
attribute vec4 aAO;
#endif
#ifdef HAS_TAN
attribute vec4 tangent; varying vec4 vT;
#endif
#ifdef HAS_SOFT
attribute vec3 aSoft; varying vec3 vS;
#endif
#ifdef HAS_LINE
attribute vec4 aLine; varying vec4 vLine;
#endif
#ifdef HAS_COL
attribute vec4 aCol; varying vec4 vCol;
#endif
#ifdef HAS_HIDE
attribute vec4 aHide;
#endif
#ifdef HAS_HAIR
attribute vec4 aHair; varying vec4 vHair;
#endif
#if defined(HAS_HAIR) || defined(HOODIE) || defined(PAINTED)
varying vec3 vRn;
#endif
#ifdef HAS_PART
attribute vec4 aPart; varying float vPart;
#endif
#ifdef HAS_SK8
attribute vec4 aSk1, aWt1;
#endif
uniform vec3 uWear; uniform float uPush, uOutline, uFar, uCuff; uniform vec2 uRes;
#ifdef HEM
${HEM_FN}
#endif
varying vec3 vP, vN, vR; varying vec2 vUv; varying vec4 vAO;
void main(){
  vec3 transformed = position, objectNormal = normal;
  #include <morphnormal_vertex>
  #include <morphtarget_vertex>
  vec3 n = objectNormal;
  #ifdef HAS_HIDE
    transformed -= normal * uPush * max(aHide.z * uWear.x, aHide.w * uWear.y);
  #endif
  #if defined(HAS_HAIR) && defined(HAS_PART)   // the drawing shows the fringe with a long shadow below its tips: in the shadow pass it stands further off the forehead than on screen
    if (aPart.x > 3.5 && aPart.x < 4.5) { float q = clamp((1.56 - position.y) / .12, 0., 1.); transformed.z += uFar * .0080 * (1. - (1. - q) * (1. - q)); }
  #endif
  #ifdef TUCK   // belly and waistbands give way under the hoodie, so that they never show through when she bends
    { float k = uWear.x * smoothstep(.840, .885, position.y) * (1. - smoothstep(1.000, 1.070, position.y)) * step(abs(position.x), .22); transformed.xz = vec2(0., -.012) + (transformed.xz - vec2(0., -.012)) * (1. - .20 * k);
      // collar bone and shoulder sink a centimetre from the edge of the neckline outwards: raised arms do not press them through the cloth
      float d = abs(position.x) - max(position.y - 1.20, 0.) * .90; transformed -= normal * .012 * uWear.x * smoothstep(.008, .036, d) * smoothstep(1.150, 1.225, position.y) * (1. - smoothstep(1.33, 1.37, position.y)) * smoothstep(-.03, .01, position.z) * step(abs(position.x), .20); }
  #endif
  #ifdef HEM   // the hem slides up over a lifted thigh as one band, the cloth above it gives way in a soft fold
    { float a = hemLift(position), h = clamp((position.y - .880) / .230, 0., 1.);
      transformed.y += a * (1. - h * h * (3. - 2. * h)); float f = 4. * h * (1. - h); transformed += vec3(normal.x, 0., normal.z) * a * .22 * f; n = normalize(n - vec3(0., 1., 0.) * a * 3.4 * (1. - 2. * h) * step(.001, h) * step(h, .999)); }
  #endif
  vR = position; vUv = uv;
  #ifdef HAS_AO
    vAO = aAO;
  #else
    vAO = vec4(1.);
  #endif
  mat4 m = mat4(1.);
  #include <skinbase_vertex>
  #ifdef USE_SKINNING
    m = boneMatX*skinWeight.x + boneMatY*skinWeight.y + boneMatZ*skinWeight.z + boneMatW*skinWeight.w;
    #ifdef HAS_SK8   // eight bones per point; the loader has normalised the first four on their own
      float s1 = dot(aWt1, vec4(1.)), s0 = 1. - s1; m = m * s0 + getBoneMatrix(aSk1.x)*aWt1.x + getBoneMatrix(aSk1.y)*aWt1.y + getBoneMatrix(aSk1.z)*aWt1.z + getBoneMatrix(aSk1.w)*aWt1.w; m /= dot(skinWeight, vec4(1.)) * s0 + s1;
    #endif
  #else
    m = modelMatrix;
  #endif
  vec4 wp = m * vec4(transformed, 1.); mat3 m3 = mat3(m);
  vP = wp.xyz; vN = normalize(m3 * n);
  #ifdef HAS_TAN
    vT = vec4(normalize(m3 * tangent.xyz), tangent.w);
  #endif
  #ifdef HAS_SOFT
    vS = normalize(m3 * aSoft);
  #endif
  #ifdef HAS_LINE
    vLine = aLine;
  #endif
  #ifdef HAS_COL
    vCol = aCol;
  #endif
  #ifdef HAS_HAIR
    vHair = aHair;
  #endif
  #if defined(HAS_HAIR) || defined(HOODIE) || defined(PAINTED)
    vRn = normal;
  #endif
  #ifdef HAS_PART
    vPart = aPart.x;
  #endif
  gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.);
  #ifdef WIRE
    gl_Position.z -= .00012 * gl_Position.w;
  #endif
  #ifdef IRIS   // the iris lies on the eye white like a contact lens: the white loses the depth test by .8 mm without moving on screen, so the two never fight and the lids still cover both
    if (aPart.x < .5) { vec4 q = projectionMatrix * viewMatrix * vec4(vP - normalize(cameraPosition - vP) * .0008, 1.); gl_Position.z = q.z / q.w * gl_Position.w; }
  #endif
  #ifdef HOODIE   // the front of a cuff wins over the hand inside it: a thumb that presses against the cloth never shows through
    if (aPart.x > 1.5 && aPart.x < 3.5) {
      vec3 to = normalize(cameraPosition - vP); float t = dot(vec3(abs(position.x), position.yz) - vec3(.4026, .906, .0088), vec3(.6307, -.7695, .1012));
      vec4 q = projectionMatrix * viewMatrix * vec4(vP + to * uCuff * smoothstep(-.10, -.05, t) * smoothstep(.02, .30, dot(vN, to)), 1.); gl_Position.z = q.z / q.w * gl_Position.w;
    }
  #endif
  #ifdef LIFT   // drawn lines sit a hair's breadth in front of the skin they follow
    { vec4 q = projectionMatrix * viewMatrix * vec4(vP + normalize(cameraPosition - vP) * (aPart.x > 2.5 ? 0. : LIFT), 1.); gl_Position.z = q.z / q.w * gl_Position.w; }
  #endif
  #ifdef OUTLINE
    float w = uOutline;
    #ifdef HAS_LINE
      w *= aLine.x;
    #endif
    #ifdef HAS_HAIR   // locks taper: so does their line
      w *= aPart.x > 4.5 ? .3 : (1. - .45 * smoothstep(.55, 1., aHair.w)) * (1. - .7 * smoothstep(.94, 1., aHair.w)) * mix(1., aPart.x < .5 ? .7 : .05, smoothstep(.34, .10, aHair.w));
    #endif
    #ifdef HAS_HIDE   // no line on skin that is tucked under cloth
      w *= 1. - clamp(max(aHide.z * uWear.x, aHide.w * uWear.y) * 2.5, 0., 1.);
    #endif
    vec4 c2 = projectionMatrix * viewMatrix * vec4(vP + vN * .001, 1.);
    vec2 d = (c2.xy / c2.w - gl_Position.xy / gl_Position.w) * uRes; float l = length(d);
    // .8 mm wide on the model like the drawn line, but on screen never thinner than a pixel or so from afar and never a thick band close up
    float px = clamp(.0008 * projectionMatrix[1][1] * uRes.y * .5 / gl_Position.w, 1.05 * uRes.y / 1000., 4.6 * uRes.y / 1000.) * w; px = min(px, .0022 * projectionMatrix[1][1] * uRes.y * .5 / gl_Position.w);
    gl_Position.xy += (l > 1e-5 ? d / l : vec2(0.)) * min(l * 40., 1.) * px * 2. / uRes * gl_Position.w;
    #ifdef HAS_LINE   // skin: the line lies 3 mm behind, so that only real edges are drawn and not every shallow dip seen at a slant
      vec4 q = projectionMatrix * viewMatrix * vec4(vP - normalize(cameraPosition - vP) * .003, 1.); gl_Position.z = q.z / q.w * gl_Position.w;
    #else   // cloth and hair: 2 mm behind, the same at every distance; the cords rest on the chest and keep theirs
      float back = .002;
      #ifdef HAS_PART
        #ifndef HAS_HAIR
          back = aPart.x > 6.5 ? 0. : .0015;
        #endif
      #endif
      vec4 q = projectionMatrix * viewMatrix * vec4(vP - normalize(cameraPosition - vP) * back, 1.); gl_Position.z = q.z / q.w * gl_Position.w;
    #endif
  #endif
}`;

const COMMON = /* glsl */`
precision highp float; precision highp sampler2DShadow;
uniform vec3 uL, uKey, uAmb, uRimDir, uRimCol, uFill, uWear; uniform int uMode; uniform float uShadowOn, uShadowR, uHairShR, uDetail; uniform vec2 uDepthR;
uniform sampler2DShadow uShadow, uHairSh; uniform mat4 uShadowM, uHairShM;
varying vec3 vP, vN, vR; varying vec2 vUv; varying vec4 vAO;
#define sat(x) clamp(x, 0., 1.)
vec3 s2l(vec3 c){ return pow(c, vec3(2.2)); }
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
float pcf(sampler2DShadow t, vec3 c, float r){
  if (any(lessThan(c, vec3(0.))) || any(greaterThan(c, vec3(1.)))) return 1.;
  float s = 0., a = ign(gl_FragCoord.xy) * 6.2831853;
  for (int i = 0; i < 14; i++) { float k = sqrt((float(i) + .5) / 14.), g = float(i) * 2.39996323 + a; s += texture(t, vec3(c.xy + vec2(cos(g), sin(g)) * k * r, c.z)); }
  return s / 14.;
}
float keyShadow(vec3 N, float bias){
  if (uShadowOn < .5) return 1.;
  float c = sat(dot(N, uL)); vec3 q = vP + N * (bias * (1.4 - c)) + uL * .0015; vec4 s = uShadowM * vec4(q, 1.); return smoothstep(.12, .88, pcf(uShadow, s.xyz, uShadowR));
}
float hairShadow(vec3 N){
  if (uShadowOn < .5) return 1.;
  vec4 s = uHairShM * vec4(vP + N * .0008, 1.); return pcf(uHairSh, s.xyz, uHairShR);
}
float D_ggx(float nh, float a){ float a2 = a*a, d = nh*nh*(a2 - 1.) + 1.; return a2 / (3.14159 * d * d); }
float spec(vec3 N, vec3 V, vec3 L, float rough){ vec3 H = normalize(L + V); float a = rough*rough, nl = sat(dot(N,L)), nv = sat(dot(N,V)) + 1e-3, k = (rough+1.)*(rough+1.)/8.; float G = nl/(nl*(1.-k)+k) * nv/(nv*(1.-k)+k); return D_ggx(sat(dot(N,H)), max(a, .02)) * G / (4. * nv + 1e-3) * (.04 + .96 * pow(1. - sat(dot(H,V)), 5.)); }
/** soft light coming back from the far side of the set: keeps form readable where the key light does not reach */
float bounce(vec3 N){ vec3 b = normalize(vec3(-uL.x, .35, -uL.z)); float w = dot(N, b) * .5 + .5; return .80 + .42 * w * w + .14 * N.y; }
float wornAO(){ return vAO.x * mix(1., vAO.y, uWear.x) * mix(1., vAO.z, uWear.y) * mix(1., vAO.w, uWear.z); }
/** studio soft boxes seen in a reflection */
float studio(vec3 R, float rough){ float b = mix(.10, .75, rough); float k = smoothstep(.80 - b, .80 + b*.5, dot(R, uL)); float s = smoothstep(.72 - b, .72 + b*.5, dot(R, normalize(vec3(-.85, .25, .35)))) * .45; return (k + s + .18 * smoothstep(-.4, .9, R.y)) * mix(1., .30, rough); }
vec4 debugOut(vec3 alb, vec3 N, vec3 orm, float ao, vec3 lit){
  if (uMode == 1) return vec4(alb, 1.);
  if (uMode == 2) return vec4(s2l(normalize((viewMatrix * vec4(N, 0.)).xyz) * .5 + .5), 1.);
  if (uMode == 3) return vec4(s2l(vec3(orm.r * ao, orm.g, orm.b)), 1.);
  if (uMode == 4) return vec4(s2l(vec3(ao * orm.r)), 1.);
  if (uMode == 5) { float d = length(vP - cameraPosition); return vec4(s2l(vec3(1. - sat((d - uDepthR.x) / (uDepthR.y - uDepthR.x)))), 1.); }
  if (uMode == 6) { vec3 V = normalize(cameraPosition - vP); float h = dot(N, normalize(uL + vec3(0., .2, 0.))) * .5 + .5; vec3 c = mix(vec3(.13, .115, .12), vec3(.66, .62, .60), smoothstep(.15, 1., h)) * mix(.45, 1., ao * orm.r) + pow(1. - sat(dot(N, V)), 3.) * .16 + spec(N, V, uL, .42) * .5; return vec4(c, 1.); }
  return vec4(lit, 1.);
}`;

const SKIN = /* glsl */`
uniform sampler2D tAlb, tNrm, tOrm; uniform float uBlush; varying vec4 vT;
#ifdef FACE
varying vec3 vS; varying vec4 vLine; uniform vec3 uRoot; uniform mat4 uHeadM;
#else
varying vec3 vRn;
#endif
/** the drawn shade of head and hair on neck and chest: x = 1 lit .. 0 shade, y = its warm rim; p: rest position in cm */
vec2 neckShade(vec3 p){
  float b = 1. - uWear.x, n = mix(mix(129.35, 132.3, b) - mix(2.4, .7, b) * tanh(p.x / 4.2), mix(123., 131.5, b), smoothstep(1.5, -2.5, p.z)), d = p.y - n, e = mix(.16, 1.1, b);   // without the hood nothing but the chin shades the neck: soft, above the collar bones
  return vec2(1. - smoothstep(-e, e, d), uWear.x * smoothstep(-.12, .22, d) * smoothstep(mix(1.5, .95, smoothstep(-2., 1., p.x)), .15, d) * mix(.55, 1., smoothstep(-1.5, 1.2, p.x)));
}
void main(){
  vec3 tn = texture(tNrm, vUv).xyz * 2. - 1.; vec3 N0 = normalize(vN), T = normalize(vT.xyz - N0 * dot(N0, vT.xyz)), B = cross(N0, T) * vT.w; tn.xy *= uDetail;
  vec3 N = normalize(T * tn.x + B * tn.y + N0 * tn.z), V = normalize(cameraPosition - vP);
  vec3 alb = s2l(texture(tAlb, vUv).rgb), orm = texture(tOrm, vUv).rgb; float ao = wornAO();
  #ifdef FACE
    float scalp = uWear.z * max(sat(orm.b * 1.1), smoothstep(1.550, 1.558, vR.y)); alb = mix(alb, s2l(uRoot), scalp);   // under the hair the scalp takes the hair colour, so no bright skin blinks through between two locks
    float hy = vR.y * 100., hz = vR.z * 100.;
    float jz = clamp(hz, -1.8, 6.5), hj = 139.796 + jz * (-.91403 + jz * (.06678 + jz * (.01002 - jz * .00206)));   // where the form turns under, from the lobe of the ear to the chin, measured on the face grid
    float neck = mix(smoothstep(.22, .78, vLine.y), smoothstep(hj + .20, hj - .20, hy), smoothstep(-1.6, -.4, hz)), own = max(neck, vLine.z);   // underside of the jaw and neck, painted on the points along the loops of the face grid
    vec3 Ns = normalize(mix(normalize(vS), N, own));
    vec2 q = vec2(abs(vR.x) - .0470, vR.y - 1.4145) * vec2(36., 60.); float bl = exp(-dot(q, q)) * smoothstep(.03, .06, vR.z) * uBlush; alb = mix(alb, s2l(vec3(.965, .53, .47)), .50 * bl);
    vec3 vh = V * mat3(uHeadM);
    vec2 nq = vec2(vR.x * 100., vR.y * 100. - 142.4) / vec2(1.5, 1.5); alb = mix(alb, s2l(vec3(.994, .862, .792)), .80 * smoothstep(1.5, .7, length(nq)) * max(smoothstep(.26, .52, abs(vh.y)), smoothstep(.22, .62, abs(vh.x))) * step(6., hz));   // the blush on the tip of the nose belongs to the front view and fades as she turns
    // the face is lit like a drawing: only the turn of the light matters for the cheeks; the plane under the jaw belongs to the neck
    float back = max(own, max(smoothstep(.052, .064, abs(vR.x)) * smoothstep(.030, .012, vR.z), smoothstep(.004, -.012, vR.z))); vec3 Lf = normalize(uL * vec3(1., .28, 1.)); float hs = hairShadow(N0), ndl = dot(Ns, uL), ks = keyShadow(N0, .004); ao = mix(1., ao, back);
    // under the hair the side of the face and the neck lie in one calm shade; on the neck it ends in a slanted edge as in the drawing
    vec2 nks = neckShade(vR * 100.); float ns = nks.x, rim = nks.y * neck * smoothstep(-1., 1.5, hz); ks = mix(mix(ks, .10, uWear.z), mix(ks, ns, max(uWear.z, smoothstep(-1., 1.5, hz))), neck);
    float sh = mix(hs, ks, smoothstep(.10, .70, back));
    float jx = abs(vR.x) * 100., front = smoothstep(-.78, .20, dot(Ns, Lf)); front = mix(front, front * front * (3. - 2. * front), .35); float form = mix(front, smoothstep(-.06, .20, ndl + (ao - 1.) * .24), own); float onto = (1. - hs) * (1. - smoothstep(.10, .70, back));
    // the ear is part of the drawing too: clear skin with a little shade, never lost under the hair
    float ear = sat(vLine.z * 1.25); sh = mix(sh, 1., .85 * ear); form = mix(form, smoothstep(-.60, -.15, dot(Ns, Lf)), ear); ao = mix(ao, 1., .75 * ear);
    float deep = uWear.z * smoothstep(6.15, 6.60, jx) * smoothstep(2.8, 1.4, vR.z * 100.) * smoothstep(138.6, 139.6, vR.y * 100.) * smoothstep(142.8, 142.0, vR.y * 100.) * (1. - ear);
    // the red stroke belongs to the front view of the drawing and fades out when she turns
    deep *= smoothstep(.80, .965, vh.z);
  #else
    vec3 Ns = N; float neck = 1.;
    // neck and chest: the slanted shade of the drawing instead of the ragged shadows of single locks
    vec3 rc = vR * 100.; float nk = smoothstep(-.05, .30, normalize(vRn).z) * smoothstep(11., 8., abs(rc.x)) * step(110., rc.y) * max(uWear.z, smoothstep(-1., 1.5, rc.z)); vec2 nks = neckShade(rc); float rim = nks.y * nk;
    float mid = abs(rc.x) / (.7 + .55 * max(rc.y - 124.5, 0.)); alb *= mix(vec3(1.), vec3(.957, .850, .838), nk * uWear.x * nks.x * (1.10 - .60 * exp(-mid * mid)) * smoothstep(131.8, 130., rc.y)); ao = mix(ao, max(ao, .86), nk);
    float ndl = dot(N, uL), sh = mix(keyShadow(N0, .0045), nks.x, nk), form = mix(smoothstep(-.10, .22, ndl + (ao - 1.) * .26), 1., nk * .9);
  #endif
  #ifndef FACE
    float onto = 0., deep = 0.;
  #endif
  float lit = form * sh;
  #ifndef FACE   // the front of the legs carries the shading of the drawing: scene light only leans on it
    float pw = smoothstep(-.05, .45, normalize(vRn).z) * smoothstep(.80, .73, vR.y) * step(abs(vR.x), .19); lit = mix(lit, max(lit, .70 + .30 * form * mix(.5, 1., sh)), pw);
  #endif
  float term = lit * (1. - lit) * 4. * (1. - onto);
  // painted skin shade: a clear pink that keeps its glow; creases go deeper and redder, never grey
  vec3 tint = mix(vec3(.970, .860, .825), mix(vec3(.870, .650, .620), vec3(.735, .455, .440), uWear.x), neck);   // the face stays clean from every side; only what lies under the jaw and in the hood goes deep
  float open = smoothstep(.45, .95, ao) * smoothstep(.10, -.60, ndl); tint = mix(tint, max(tint, vec3(.80, .565, .550)), .7 * open * (1. - onto)); tint = mix(tint, vec3(.975, .590, .550), onto);   // the shadow of the hair on the face is a clear, light salmon
  float limb = 0.;
  #ifndef FACE
    limb = smoothstep(1.27, 1.21, vR.y); tint = mix(tint, mix(vec3(.890, .655, .625), vec3(.955, .790, .755), smoothstep(.15, .85, sh)), limb); float bk = smoothstep(.2, -.4, normalize(vRn).z) * smoothstep(.80, .73, vR.y) * step(abs(vR.x), .19); tint = mix(tint, vec3(.970, .840, .810), bk * .65 * smoothstep(.30, .95, dot(N0, V)));   // arms, hands, trunk and legs: where the form turns away the skin only gets a little warmer; a thrown shadow is one step deeper
  #endif
  vec3 shade = alb * tint * uAmb * mix(bounce(N), 1., .45), light = alb * uKey;
  vec3 col = mix(shade, light, lit); 
  #ifdef FACE
    term *= mix(.12, 1., own);   // the light runs out over the cheek in one soft sweep, without a red seam
  #endif
  col = mix(col, alb * vec3(1.03, .565, .43) * mix(uAmb, uKey, .6), term * mix(.34, .15, limb));
  col = mix(col, alb * vec3(.80, .135, .15) * mix(uAmb, uKey, .6), .85 * deep);   // between jaw and hair: a deep warm red
  col = mix(col, alb * vec3(.905, .375, .285) * mix(uAmb, uKey, .55), .62 * rim);   // warm rim along the shade of the head
  float oc = smoothstep(.05, .88, ao * orm.r); col *= mix(mix(vec3(.66, .40, .38), vec3(.88, .68, .66), limb), vec3(1.), mix(oc, 1., lit * .30));
  col += alb * uFill * (.35 + .65 * sat(dot(N, normalize(vec3(-uL.x, .1, abs(uL.z)))) * .5 + .5));
  float sp = spec(N, V, uL, max(orm.g - .06, .26));
  #ifdef FACE
    sp *= .16 * (1. - scalp);
  #endif
  col += uKey * sp * lit * .50; float nv = sat(dot(N0, V));
  col *= mix(vec3(1.), vec3(.975, .79, .765), smoothstep(.48, .16, nv) * limb * .50);   // the drawn salmon edge along arms and legs
  float edge = 1.;
  #ifdef FACE   // the crease between jaw and neck is no outline: no rim light there
    edge = 1. - 4. * vLine.y * (1. - vLine.y);
  #endif
  col += uRimCol * (1. - .7 * limb) * vec3(1., .86, .80) * smoothstep(.45, .95, pow(1. - nv, 1.6)) * smoothstep(-.1, .7, dot(N0, uRimDir)) * ao * .8 * edge;
  #ifndef FACE   // inside the hoodie it gets dark: the skin fades into the shade of the cloth a few centimetres behind the edge of the neckline
    float inb = uWear.x * smoothstep(.020, .078, max(abs(vR.x) - max(vR.y - 1.20, 0.) * .90, (1.185 - vR.y) * .8)) * smoothstep(1.01, 1.04, vR.y) * smoothstep(1.37, 1.32, vR.y) * smoothstep(-.05, -.01, vR.z) * step(abs(vR.x), .22); col = mix(col, vec3(.074, .064, .070), inb);
  #endif
  gl_FragColor = debugOut(alb, N, orm, ao, col);
}`;

const CLOTH = /* glsl */`
uniform sampler2D tAlb, tNrm, tOrm; uniform vec3 uShade, uTintA; uniform vec2 uArm; varying vec4 vT; varying float vPart;
#if defined(HOODIE) || defined(PAINTED)
varying vec3 vRn;
#endif
#ifdef TRIM
${HEM_FN}
#endif
void main(){
  float face = gl_FrontFacing ? 1. : -1.; vec3 N0 = normalize(vN) * face, V = normalize(cameraPosition - vP);
  vec3 T = normalize(vT.xyz - N0 * dot(N0, vT.xyz)), B = cross(N0, T) * vT.w * face;
  vec3 tn = texture(tNrm, vUv).xyz * 2. - 1.; tn.xy *= uDetail; vec3 alb = s2l(texture(tAlb, vUv).rgb), orm = texture(tOrm, vUv).rgb; float ao = wornAO();
  #ifdef HOODIE   // a raised arm pulls the cloth around the armpit tight: the painted folds of the hanging sleeve go out there
    { float k = (vR.x > 0. ? uArm.x : uArm.y) * smoothstep(1.30, .60, length((vec3(abs(vR.x), vR.y, vR.z) - vec3(.170, 1.180, .015)) / vec3(.085, .110, .110))); vec2 q = vec2(atan(vR.z + .01, 1.235 - vR.y), vR.y * 9.); float w = sin(q.x * 7. + sin(q.y * 1.7 + vR.x * 20.) * .8) * .5 + .5; vec3 plain = vec3(.268, .258, .262) * mix(.80, 1.06, smoothstep(.10, .75, w)); alb = mix(alb, plain, k); tn.xy *= 1. - .8 * k; orm.r = mix(orm.r, 1., k); }
  #endif
  alb *= uTintA;
  #ifdef HOODIE   // turned over, the shell shows the plain inside of the cloth
    if (face < 0.) alb = mix(alb, vec3(dot(alb, vec3(.3, .6, .1))), .3) * .55;
  #endif
  vec3 N = normalize(T * tn.x + B * tn.y + N0 * tn.z);
  // the folds are painted into the colour; light adds the big form only, with a soft edge
  float ndl = dot(normalize(mix(N0, N, .55)), uL), sh = keyShadow(N0, .005), form = smoothstep(-.22, .34, ndl + (ao - 1.) * .34), lit = form * mix(.10, 1., sh);
  #if defined(HOODIE) || defined(PAINTED)   // the front carries the shading of the drawing: scene light only leans on it
    float pw = smoothstep(.0, .5, normalize(vRn).z) * step(.5, face); lit = mix(lit, max(lit, .62 + .38 * form * mix(.5, 1., sh)), pw);
  #endif
  vec3 shd = uShade;
  #ifdef TRIM   // the white binding stays light in the shade
    shd = mix(shd, vec3(.80, .77, .82), smoothstep(.25, .6, alb.g));
  #endif
  vec3 col = mix(alb * shd * uAmb * mix(bounce(N), 1., .35), alb * uKey, lit); float occ = ao * orm.r; col *= mix(vec3(.50, .46, .50), vec3(1.), smoothstep(.02, .85, mix(occ, 1., lit * .30)));
  col += alb * uFill * (.35 + .65 * sat(dot(N, normalize(vec3(-uL.x, .1, abs(uL.z)))) * .5 + .5)) * occ;
  #ifdef TRIM   // right under the hem of the hoodie lies a narrow deep shadow, as drawn; it travels with the hem
    { float y0 = .827 + hemLift(vR); col *= mix(vec3(1.), vec3(.40, .37, .40), smoothstep(y0 - .0125, y0 - .0065, vR.y) * uWear.x); }
  #endif
  float nv = sat(dot(N0, V)); col += alb * (uKey * lit * .7 + uAmb * .2) * pow(1. - nv, 3.) * .22 * occ;
  col += uKey * spec(N, V, uL, orm.g) * lit * mix(.55, 0., orm.b); col += alb * uKey * studio(reflect(-V, N), orm.g) * orm.b * 1.7 * ao;
  col += uRimCol * (.25 + .75 * alb) * pow(1. - nv, 4.) * .42 * smoothstep(-.1, .7, dot(N0, uRimDir)) * ao;
  gl_FragColor = debugOut(alb, N, orm, ao, col);
}`;

const HAIR = /* glsl */`
uniform sampler2D tStrand, tNrm, tFront; uniform vec3 uOuter, uInner, uGloss; uniform float uPaint; uniform mat4 uHeadM; varying vec4 vT; varying vec4 vHair; varying float vPart; varying vec3 vRn;
void main(){
  float face = gl_FrontFacing ? 1. : -1.; vec3 S = normalize(vN) * face, V = normalize(cameraPosition - vP), T = normalize(vT.xyz - S * dot(S, vT.xyz)), B = cross(S, T);
  vec3 st = texture(tStrand, vUv).rgb, tn = texture(tNrm, vUv).xyz * 2. - 1.; vec3 N = normalize(S * max(tn.z, .2) + (B * tn.x + T * tn.y * .5) * uDetail);
  float ao = wornAO(), rt = mix(1., smoothstep(.02, .07, vHair.w), step(vPart, 4.5)), inner = vHair.y * rt, tuck = smoothstep(.45, .05, vHair.x) * (1. - inner) * rt, h = vR.y * 100., x = vR.x * 100., z = vR.z * 100.; vec3 vh = V * mat3(uHeadM);
  // painted colour (display values): base, light and dark strands, drawn lines
  vec3 c = mix(uOuter, uInner, inner); float tone = (st.r - .5) * 2. + (vHair.x - .5) * .4 + (vHair.z - .5) * .12; c *= 1. + tone * mix(.34, .16, inner); c = mix(c, uOuter * vec3(.66, .65, .68), tuck);   // tuck: the inside of a lock, dark and plain
  // crown: the whorl catches the light from above
  float cr = exp(-pow(length(vec3(x, (h - 158.8) * .95, (z - 2.6) * .72)) / 5.2, 2.)) * (1. - inner); c = mix(c, uOuter * vec3(1.80, 1.80, 1.76) * (1. + tone * .16), .86 * cr);
  // soft streaks of light round the head, at one height, wandering a little with the eye
  float az = atan(x, z + 1.), side = smoothstep(.25, 1.1, abs(az)), brk = st.g - .5, yr = 153.0 + clamp(vh.y, -.6, .6) * 2.1 + brk * 2.4;
  float ring = smoothstep(yr + 1.7, yr + .5, h) * smoothstep(yr - 1.9, yr - .5, h) * smoothstep(-.25, .55, dot(S, V)) * (1. - inner) * smoothstep(.42, .86, st.g) * mix(.55, .40, side) * smoothstep(.35, .8, st.b);
  float line = (1. - st.b) * rt; c = mix(c, uGloss * (1. + .08 * tone), ring); c = mix(c, uOuter * vec3(.45, .41, .42), line * mix(.80, .42, inner) * (1. - .65 * cr));
  // the front is painted after the concept drawing; it hands over to the strands where the hair turns away
  vec3 rn = normalize(vRn); float fv = smoothstep(.86, .98, vh.z), fw = smoothstep(.30, .66, rn.z * face + 1.05 * fv) * mix(smoothstep(157.4, 153.6, h), 1., fv) * smoothstep(-3., 0., z) * (1. - inner) * (1. - tuck) * step(vPart, 4.5);
  float fr = smoothstep(-2., 1., z) * step(vPart, 4.5) * smoothstep(.45, .85, vh.z);   // seen from the front the drawn colours need no rim light
  vec3 p = texture(tFront, vec2((x + 12.5) / 25., (161.5 - h) / 46.5)).rgb; float k = dot(p, vec3(.3, .6, .1)) / .2164; vec3 q = uOuter * min(k, 1.) + (uGloss - uOuter) * clamp((k - 1.) / 1.07, 0., 1.25); c = mix(c, mix(q, p, uPaint), fw);
  vec3 alb = s2l(max(c, 0.));
  float ndl = dot(normalize(mix(S, N, .5)), uL), sh = mix(keyShadow(S, .006), 1., smoothstep(152., 155., h)), form = smoothstep(-.45, .20, ndl + (st.r - .5) * .16), lit = form * mix(.30, 1., sh); lit = mix(lit, max(lit, .55 + .45 * form), max(fw * .8, inner * .6)); float occ = mix(ao * mix(1., .8, line), 1., max(fw * .75, inner * .45));
  vec3 col = mix(alb * vec3(.60, .56, .63) * uAmb * mix(bounce(S), 1., .4), alb * uKey, lit); col *= mix(vec3(.52, .47, .52), vec3(1.), smoothstep(.04, .62, occ));
  // a thin moving sheen on top of the paint keeps the hair alive when she turns
  vec3 H = normalize(uL + V), T1 = normalize(T + S * (-.10 + brk * .22)); float a1 = dot(T1, H), k1 = pow(max(1. - a1 * a1, 0.), 90.); col += s2l(uGloss) * uKey * smoothstep(.35, .95, k1 * (.55 + .8 * st.g)) * lit * (1. - inner) * smoothstep(.0, .5, dot(S, V)) * smoothstep(.3, .8, occ) * .22 * (1. - .7 * fw) * (1. - tuck);
  float nv = sat(dot(S, V)); col += alb * uFill * 1.3 * occ; col += uRimCol * (.18 + 2.0 * alb) * smoothstep(.50, .95, pow(1. - nv, 1.4)) * smoothstep(-.15, .6, dot(S, uRimDir)) * smoothstep(.1, .7, occ) * (.5 + .8 * st.r) * (1. - .7 * inner) * .6 * (1. - fw) * (1. - tuck) * (1. - fr);
  gl_FragColor = debugOut(alb, N, vec3(st.b, .38, 0.), ao, col);
}`;

const EYE = /* glsl */`
uniform sampler2D tIris; uniform float uGlow, uPupil; varying float vPart;
void main(){
  vec3 N = normalize(vN), V = normalize(cameraPosition - vP), col, alb; float x = abs(vR.x) * 100., y = vR.y * 100., sh = mix(.80, 1., hairShadow(N));
  if (vPart < .5) {   // eye white as in the painting: grey-pink at the corners, a cool light spot low inside, shade under the lashes
    float d = x - 4., top = 145.39 - .10 * d * d - (d < 0. ? .014 * d * d * d * d : 0.);
    vec3 c = mix(vec3(227., 216., 214.), vec3(239., 240., 243.), (1. - smoothstep(2.4, 3.3, x)) * (1. - smoothstep(143.4, 144.4, y))); c = mix(c, vec3(196., 178., 184.), .55 * smoothstep(-.20, .0, y - top)); alb = s2l(c / 255.); col = alb;
  } else {
    vec2 d = vUv - .5; float r = length(d) * 2.; vec2 iu = .5 + d * mix(1., uPupil, smoothstep(.9, .1, r)); alb = s2l(texture(tIris, clamp(iu, .004, .996)).rgb); col = alb * (1. + uGlow * smoothstep(.1, .8, d.y * 2.));
  }
  col *= mix(uAmb * vec3(.90, .86, .90), uKey, .62 + .38 * smoothstep(-.35, .30, dot(N, uL))) * mix(vec3(.86, .74, .76), vec3(1.), sh); col += alb * uFill * .6;
  gl_FragColor = debugOut(alb, N, vec3(1., .1, 0.), 1., col);
}`;

const LINES = /* glsl */`
varying vec4 vCol; varying float vPart; uniform float uAlpha; uniform mat4 uHeadM;
void main(){
  vec3 V = normalize(cameraPosition - vP), N = normalize(vN); vec3 alb = s2l(vCol.rgb); vec3 col = alb * mix(uAmb * .8, uKey, .75) + alb * uFill * .5;
  gl_FragColor = debugOut(alb, N, vec3(1., .6, 0.), 1., col); gl_FragColor.a = vCol.a;
  #ifdef THROUGH
    // brows and upper lashes show through the fringe, on the side that faces the viewer
    vec3 o = normalize(mat3(uHeadM) * (vR - vec3(0., 1.445, -.02))); gl_FragColor.a *= uAlpha * smoothstep(.30, .62, dot(o, V)) * (vPart < .5 ? 1. : vPart < 1.5 ? .8 * mix(1., smoothstep(.80, .95, (V * mat3(uHeadM)).z), smoothstep(6.2, 6.6, abs(vR.x) * 100.)) : 0.);
  #endif
}`;

const MOUTH = /* glsl */`
varying vec4 vCol; varying float vPart;
void main(){
  vec3 N = normalize(vN) * (gl_FrontFacing ? 1. : -1.), V = normalize(cameraPosition - vP); vec3 alb = s2l(vCol.rgb); float h = dot(N, uL) * .5 + .5; vec3 col = alb * mix(uAmb * .80, uKey, smoothstep(.15, .7, h));
  if (vPart > 1.5) col += pow(sat(dot(N, normalize(uL + V))), 30.) * .14;
  gl_FragColor = debugOut(alb, N, vec3(1., .3, 0.), 1., col);
}`;

const OUTLINE = /* glsl */`
uniform vec3 uLine;
void main(){ if (uMode != 0 && uMode != 6) discard; gl_FragColor = vec4((uMode == 6 ? vec3(.05) : uLine) * mix(uAmb, uKey, .5), 1.); }`;

const PROP = /* glsl */`
varying vec4 vCol; varying float vPart;   // part: roughness, +2 metal, +4 glowing
void main(){
  vec3 N = normalize(vN) * (gl_FrontFacing ? 1. : -1.), V = normalize(cameraPosition - vP), alb = s2l(vCol.rgb); float glow = step(3.5, vPart), metal = step(1.5, vPart) * (1. - glow), rough = vPart - 2. * metal - 4. * glow, ao = vAO.x;
  float ndl = dot(N, uL), sh = keyShadow(N, .004), lit = smoothstep(-.15, .55, ndl + (ao - 1.) * .3) * sh; vec3 R = reflect(-V, N); float nv = sat(dot(N, V));
  vec3 col = mix(alb * vec3(.50, .45, .50) * uAmb * bounce(N), alb * uKey, lit) * mix(.45, 1., ao);
  col += uKey * spec(N, V, uL, max(rough, .12)) * lit * mix(.8, 0., metal); col += alb * uKey * studio(R, rough) * metal * 1.7 * ao; col += uKey * studio(R, rough) * (.03 + .5 * pow(1. - nv, 5.)) * (1. - rough) * (1. - metal);
  col += alb * uFill * ao; col += uRimCol * (.2 + .8 * alb) * smoothstep(.5, .95, pow(1. - nv, 1.5)) * smoothstep(-.1, .7, dot(N, uRimDir)); col = mix(col, alb * 1.15, glow);
  gl_FragColor = debugOut(alb, N, vec3(1., rough, metal), ao, col);
}`;

const WIRE = /* glsl */`
uniform vec4 uWire; void main(){ gl_FragColor = uWire; }`;

const FRAGS = { SKIN, CLOTH, HAIR, EYE, LINES, MOUTH, OUTLINE, PROP, WIRE };

export function attributeDefines(geo) {
  const d = {}, a = geo.attributes, map = { HAS_AO: 'aAO', HAS_TAN: 'tangent', HAS_SOFT: 'aSoft', HAS_LINE: 'aLine', HAS_COL: 'aCol', HAS_HIDE: 'aHide', HAS_HAIR: 'aHair', HAS_PART: 'aPart', HAS_SK8: 'aSk1' };
  for (const k in map) if (a[map[k]]) d[k] = 1;
  if (geo.userData.hem) d.HEM = 1; if (geo.userData.tuck) d.TUCK = 1;
  return d;
}

/** edge pixels are only partly covered: take every interpolated value inside the covered part, otherwise thin triangles shoot far past their range and sparkle */
const inside = src => src.replace(/\bvarying\b/g, 'centroid varying');

export function surface(kind, geo, uniforms = {}, defines = {}, extra = {}) {
  const u = { ...U, uPush: { value: 0.005 }, uOutline: { value: 1.15 } };
  for (const k in uniforms) u[k] = uniforms[k]?.isUniform || (uniforms[k] && typeof uniforms[k] === 'object' && 'value' in uniforms[k]) ? uniforms[k] : { value: uniforms[k] };
  return new THREE.ShaderMaterial({ uniforms: u, defines: { ...attributeDefines(geo), ...defines }, vertexShader: inside(VERT), fragmentShader: inside(COMMON + FRAGS[kind]), ...extra });
}

/** depth only variant for the shadow passes */
export function depthMaterial(geo, side = THREE.DoubleSide) {
  return new THREE.ShaderMaterial({ uniforms: { ...U, uPush: { value: 0.005 }, uOutline: { value: 0 } }, defines: attributeDefines(geo), vertexShader: VERT, fragmentShader: 'void main(){ gl_FragColor = vec4(1.); }', side, colorWrite: false });
}
