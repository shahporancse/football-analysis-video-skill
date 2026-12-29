"""Draws the match: players, pitch, stadium, ball and ground graphics, with OpenGL on the processor (no browser, no graphics card).

    S = Stage(1080, 1920); p = S.player('barcelona-2017', 'MESSI', 10, skin='#e6b08c', hair='#5a3a26', beard='#7a4a2c')
    img, mask, depth = S.shoot(cam, [(p, x, z, yaw, pose)], ball=(x, y, z), marks=[ring(...), beam(...)])
"""
import math, os
import numpy as np
import moderngl
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import kits
from rig import BODY, HERE, ID, PARTS, Rig

NOISE = """
float h3(vec3 p){ p = fract(p*.3183099+.1); p *= 17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float n3(vec3 x){ vec3 i=floor(x),q=fract(x); q=q*q*(3.-2.*q); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),q.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),q.x),q.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),q.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),q.x),q.y),q.z); }
float h1(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
"""
WORN = """
float ln(float d, float w){ float f = fwidth(d); return (1. - smoothstep(w - f*.5, w + f, abs(d)))*min(1., 2.6*w/max(f, 1e-5)); }
float chalk(vec2 g){float L = 0.; vec2 p = vec2(abs(g.x), abs(g.y)); float w = .055;
  if (p.x < 52.56 && p.y < 34.06) { L = max(ln(p.x-52.5,w), ln(p.y-34.,w)); L = max(L, ln(g.x,w)); L = max(L, ln(length(g)-9.15,w)); L = max(L, 1.-smoothstep(.11,.15,length(g)));
    float bx = 52.5-p.x; if (p.y < 20.21) L = max(L, ln(bx-16.5,w)); if (bx < 16.55) L = max(L, ln(p.y-20.16,w)); if (p.y < 9.21) L = max(L, ln(bx-5.5,w)); if (bx < 5.55) L = max(L, ln(p.y-9.16,w));
    if (bx > 16.5) L = max(L, ln(length(vec2(bx-11., g.y))-9.15,w)); L = max(L, 1.-smoothstep(.10,.14,length(vec2(bx-11., g.y)))); L = max(L, ln(length(vec2(bx, p.y-34.))-1.,w)); } return L; }
float worn(vec2 g){ vec2 q = vec2(52.5 - abs(g.x), g.y); float n = n3(vec3(g*1.7, 3.)), f = n3(vec3(g*6.5, 7.));
  float a = 1.05 - length(vec2((q.x - 1.9)/2.7, q.y/3.7)); a = max(a, .75 - length(q - vec2(11., 0.))/.85); a = max(a, .62 - length(vec2((q.x - 5.6)/1.5, q.y/3.4)));
  return clamp((a + (n - .5)*.75 + (f - .5)*.45)*1.5, 0., 1.)*uWorn; }
"""
LIGHT = """
uniform vec3 uSun, uEye, uRim; uniform mat4 uLight; uniform sampler2DShadow uShadow; uniform float uDim, uTV; uniform vec4 uSpot;   // spot: x, z, radius, strength
uniform float uSoft;
float shade2(vec3 w, vec3 n, float off){ vec4 q = uLight * vec4(w + n*off, 1.); vec3 s = q.xyz*.5+.5; if (any(lessThan(s.xy, vec2(0.))) || any(greaterThan(s.xy, vec2(1.)))) return 1.;
  float a = 0.; for (int i=0;i<25;i++) a += texture(uShadow, vec3(s.xy + (vec2(i%5, i/5)-2.)*uSoft, s.z - .0012)); return smoothstep(.14, .50, a/25.); }
float shade(vec3 w, vec3 n){ return shade2(w, n, .034); }
vec3 mood(vec3 c, vec3 w){ float inside = 1. - smoothstep(uSpot.z*.86, uSpot.z, length(w.xz - uSpot.xy)); float d = uDim * (1. - inside); vec3 k = c*vec3(.27,.36,.48);
  c = mix(c, k, d); return c * (1. + .12*inside*uSpot.w); }
"""
VS_BODY = """
#version 430
in vec3 pos, nor, rest; in vec2 lim; in vec4 bi, bw;
uniform mat4 B[22], VP; uniform int part; uniform float uPuff, uCurl; uniform vec3 uEyeJ; uniform float uSc, uHip, uArmY; uniform int uLong;
out vec3 vR, vN, vW, vRN; out vec2 vL; out mat3 vM;
""" + NOISE + """
void main(){
  vec3 p = pos;
  if (part == 7) { float k = smoothstep(0., .05, rest.y - (uEyeJ.y + .045*uSc) + .9*max(0., uEyeJ.z - .03*uSc - rest.z)); p += nor * uPuff * k * (1. + uCurl*(n3(rest*46.)*.62 - .31 + n3(rest*110.)*.24 - .12)); }
  if (part == 2) { float loose = smoothstep(uArmY - .12*uSc, uHip, rest.y)*step(lim.x, 0.) + .55*smoothstep(.1,.6,lim.x); p += nor*(.012*loose + .010*loose*(n3(rest*vec3(11.,5.,11.))-.5)*2.); if (uLong == 1) p -= nor*.034*smoothstep(.12,.62,lim.x); }
  if (part == 3) p += nor*(.013*smoothstep(.1,.7,lim.y) + .012*(n3(rest*vec3(22.,9.,22.))-.5));
  if (part == 5) p += nor*.0045*smoothstep(.02, .06, rest.y);
  mat4 M = B[int(bi.x)]*bw.x + B[int(bi.y)]*bw.y + B[int(bi.z)]*bw.z + B[int(bi.w)]*bw.w;
  vec4 w = M * vec4(p, 1.); vW = w.xyz; vN = mat3(M)*nor; vM = mat3(M); vRN = nor; vR = rest; vL = lim; gl_Position = VP * w;
}"""
FS_BODY = """
#version 430
in vec3 vR, vN, vW, vRN; in vec2 vL; in mat3 vM; layout(location=0) out vec4 o; layout(location=1) out vec4 m;
uniform int part, uBeard, uLong, uUnder, uPantsOn; uniform vec3 uPants; uniform vec3 uSleeve, uCol, uSkin, uHair, uBeardC, uCollar, uCuff, uHoop, uSide, uTrim; uniform vec4 uHoops[4], uBand[4]; uniform vec4 uBandC[4]; uniform float uCuffW, uSideOn;
uniform vec3 uEyeJ; uniform vec2 uNeck, uHeadZ; uniform float uSc, uHip, uArmY, uId, uLegZ, uCurl, uFlat; uniform sampler2D uKit, uNumS;
""" + NOISE + LIGHT + """
float line(float d, float w){ float f = fwidth(d)+1e-5; return 1. - smoothstep(w - f*.5, w + f*.5, abs(d)); }
float fold(vec3 p){ float f0 = n3(p*vec3(9.,3.6,9.) + n3(p*6.)*1.5); return 1. - abs(f0*2. - 1.)*abs(f0*2. - 1.); }
float up(float e, float x){ float f = fwidth(x)+1e-5; return smoothstep(e - f*.5, e + f*.5, x); }
void main(){
  float s = uSc, keep = 1., cloth = 0.; vec3 c = uCol; float cuff = uLong == 2 ? 1.86 : uLong == 1 ? .72 : .66, hem = uHip - .015*s;
  float neck = .086*s - length(vec2(vR.x, (vR.z - (uNeck.y - .012*s))*.92)) + min(0., vR.y - uNeck.x + mix(.045*s, .115*s, smoothstep(-.03, .05, vR.z - uNeck.y)))*9.;
  float hl = vR.y - (uEyeJ.y + .054*s) - .95*(vR.z - (uEyeJ.z - .02*s))*step(vR.z, uEyeJ.z - .02*s) + .008*(n3(vR*vec3(300.,60.,60.)) - .5);
  float front = step(uEyeJ.z - .035*s, vR.z);
  if (part == 0) {
    c = uSkin;
    if (vL.x < cuff - .12 && vR.y > uHip + .02 && vR.y < uNeck.x - .012*s && neck < -.012) discard;
    if (vL.y > -.5 && vL.y < .55 && vL.x < 0.) discard; if (vL.y > 1.3) discard;
    vec2 e = vec2(abs(vR.x) - uEyeJ.x, vR.y - uEyeJ.y), q = vec2(vR.x, vR.y - (uEyeJ.y - .0725*s));
    float fade = smoothstep(-.045, .0, hl)*step(vR.z, uEyeJ.z - .02*s)*step(uEyeJ.y - .05*s, vR.y); c = mix(c, uHair, fade*.55);
    if (uBeard == 1) { float jaw = up(0., (uEyeJ.y - .047*s + .5*max(0., abs(vR.x) - .034*s)) - vR.y)*step(uNeck.x + .05*s, vR.y + .35*(vR.z - uNeck.y))*step(uNeck.y + .012, vR.z); float lip = 1. - up(.0092*s, length(q/vec2(2.2,1.))); c = mix(c, uBeardC, jaw*(1.-lip)); 
      float side = step(abs(vR.z - (uHeadZ.x + .012*s)), .018*s)*step(vR.y, uEyeJ.y + .02*s)*step(uEyeJ.y - .06*s, vR.y); c = mix(c, uBeardC, side*.85); }
    float brow = front*line(e.y - .0205*s + e.x*e.x*9. + e.x*.07, .0042*s)*step(abs(e.x), .020*s);
    float lash = front*line(length((e + vec2(0.,.006))/vec2(1.25,1.)) - .0145*s, .0013)*step(.001, e.y);
    float lips = front*(1.-up(1., length(q/vec2(.022*s,.0068*s)))); c = mix(c, c*vec3(.86,.55,.52), lips*.75);
    float mouth = front*line(q.y, .0012*s)*step(abs(q.x), .02*s);
    float nose = front*(1.-up(1., length((vec2(abs(vR.x) - .008*s, vR.y - (uEyeJ.y - .046*s)))/vec2(.0045*s,.0026*s))));
    if (uLong == 1 && vL.x > .5 && vL.x < 1.86) { c = uSleeve; cloth = 1.; } if (uLong == 1 && uUnder == 0 && vL.x >= 1.80 && vL.x < 1.86) c = uCuff;
    if (uPantsOn == 1 && vL.y > .3) { c = uPants; cloth = 1.; }
    c = mix(c, vec3(.085,.055,.05), clamp(max(brow, max(lash, max(mouth*.8, nose*.55))),0.,1.));
  } else if (part == 1) { float r = length(vec2(abs(vR.x) - uEyeJ.x, vR.y - uEyeJ.y)); c = mix(vec3(.05,.03,.02), vec3(.93), up(.0062*s, r)); }
  else if (part == 2) {
    cloth = 1.; keep = min((cuff - vL.x)*.25, vL.x < 0. ? min(vR.y - hem, -neck) : 1.);
    bool torso = vL.x < .16; bool bk = vR.z < uNeck.y - .012*s;
    if (torso) { float u = vR.x/""" + str(kits.MW) + """/s; vec2 q = vec2(bk ? 1.5 - u : .5 + u, ((uArmY - vR.y)/s + .09)/""" + str(kits.MH) + """); q.x = bk ? clamp(q.x, 1.004, 1.996) : clamp(q.x, .004, .996); c = texture(uKit, vec2(q.x*.5, q.y)).rgb; }
    if (uSideOn > .5 && vL.x < 0.) { float z = (vR.z - (uNeck.y + .012*s))/s; if (abs(vRN.x) > .55) for (int i=-1;i<=1;i++) c = mix(c, uSide, line(z - float(i)*.021, .0052)); }
    if (vL.x >= .16) { c = uCol; for (int i=0;i<4;i++) { float a = cuff - vL.x; if (uHoops[i].y > 0. && (uLong != 1 || uUnder == 1)) c = mix(c, uHoop, up(uHoops[i].x, a)*(1.-up(uHoops[i].y, a))); } if (uLong != 1 || uUnder == 1) c = mix(c, uCuff, 1. - up(uCuffW, cuff - vL.x)); }
    if (vL.x < 0.) c = mix(c, uCollar, up(-.0135, neck));
  } else if (part == 3) {
    cloth = 1.; keep = min((.76 - vL.y)*.45, uHip + .05 - vR.y);
    if (vL.y > -.5) { float z = (vR.z - uLegZ)/s; float ou = step(.3, abs(vRN.x))*step(0., vRN.x*vR.x);
      if (uSideOn > .5) for (int i=-1;i<=1;i++) c = mix(c, uSide, ou*line(z - float(i)*.021, .0052)); if (uSideOn < -.5) c = mix(c, uTrim, ou*line(z, .017));
      if (vR.x > 0. && vRN.z > .1) { vec2 q = vec2((vR.x/s - .062)/.078, (uHip - .118*s - vR.y)/(.085*s)); if (q.x > 0. && q.x < 1. && q.y > 0. && q.y < 1.) { vec4 t = texture(uNumS, q); c = mix(c, t.rgb/max(t.a,.001), t.a); } } }
  } else if (part == 4) { keep = min((vL.y - 1.17)*.45, vR.y - .068*s); cloth = .6; for (int i=0;i<4;i++) if (uBand[i].y > 0.) c = mix(c, uBandC[i].rgb, up(uBand[i].x, vL.y - 1.17)*(1.-up(uBand[i].y, vL.y - 1.17))); }
  else if (part == 5) { keep = (.090*s + .018*s*smoothstep(.02, -.05, vR.z) - vR.y); if (vR.y < .015) c = mix(uCol*.55, vec3(.82), .5); else if (vRN.x*vR.x > 0. && abs(vR.z - .06*s) < .022 && fract(vR.z*62.) < .4) c = mix(uCol, vec3(1.), .6); }
  else if (part == 6) { if (vL.x < 1.9) discard; if (vL.x < 2.02) c = uCuff; }
  else { if (hl < 0.) discard; vec2 a = vec2(vR.z - (uHeadZ.x - .012*s), vR.y - (uEyeJ.y - .012*s)); if (length(a) < .03*s) discard; float t = uCurl > .5 ? n3(vR*120.) : n3(vR*vec3(260.,46.,40.)); c = c*(.72 + .6*step(.55, t)) + uCurl*.045*step(.62, t); }
  float al = clamp(keep/(fwidth(keep)+1e-6) + .5, 0., 1.); if (al < .02) discard;
  vec3 v = normalize(uEye - vW), n = normalize(vN); if (dot(n, v) < -.12) n = -n;
  if (cloth > .7) { float e = .004, f = fold(vR); vec3 g = vec3(fold(vR+vec3(e,0,0)), fold(vR+vec3(0,e,0)), fold(vR+vec3(0,0,e))) - f; vec3 rn = normalize(vRN); g -= rn*dot(g, rn); n = normalize(n - vM*g*(.0085/e)); }
  vec3 n0 = normalize(vN); if (dot(n0, v) < -.12) n0 = -n0; float d = dot(n, uSun), sh = shade2(vW, n0, cloth > .7 ? .075 : .034);
  vec3 low = part == 0 && cloth < .5 ? c*vec3(.66,.50,.47) : cloth > .5 ? c*vec3(.66,.69,.80) : c*vec3(.55,.55,.66), deep = low*vec3(.74,.74,.82);
  float lit = smoothstep(.05,.10,d)*sh; vec3 k = mix(mix(low, deep, smoothstep(-.32,-.38,d)), c, lit); k += c*.10*smoothstep(.80,.84,d)*lit;
  float rim = smoothstep(.60,.70, 1. - max(0., dot(n, v)))*smoothstep(.15,.25, dot(n, uRim)); k = mix(k, k*1.15 + vec3(.20,.24,.32), rim*(part == 1 ? 0. : part == 7 ? .10 : .75));
  if (uTV > .5) { float w = d*.5+.5; k = c*(vec3(.30,.33,.40) + vec3(.92,.88,.80)*max(0., d)*(.35+.65*sh) + .22*w); }
  o = vec4(mood(k, vW), al); m = vec4(uId, 0., 0., al);
}"""
VS_W = """
#version 430
in vec3 pos; in vec3 nor; in vec3 uvm; uniform mat4 VP, M; out vec3 vW, vN, vU; void main(){ vec4 w = M*vec4(pos,1.); vW = w.xyz; vN = mat3(M)*nor; vU = uvm; gl_Position = VP*w; }"""
FS_PITCH = """
#version 430
in vec3 vW, vN, vU; layout(location=0) out vec4 o; layout(location=1) out vec4 m; uniform sampler2D uN; uniform vec3 uGrass; uniform float uWorn;
""" + NOISE + WORN + LIGHT + """
void main(){ vec2 g = vW.xz; float far = clamp(length(uEye - vW)/45., 0., 1.);
  float a = texture(uN, g*.32).r, b = texture(uN, g*.071 + .3).r, e = texture(uN, g.yx*.013).r; float st = smoothstep(.49,.51, abs(fract(g.x/11.)-.5)*2.);
  vec3 c = uGrass*(.83 + .20*st); c *= .80 + .36*mix(a, .5, far) + .22*(b-.5) + .16*(e-.5); c = mix(c, c*vec3(1.22,1.12,.72), smoothstep(.56,.72,e)*.25); float wo = worn(g); c = mix(c, vec3(.40,.31,.17)*(.72 + .5*a), wo*.62);
  float L = chalk(g);
  c = mix(c, vec3(.80,.86,.88)*(.85+.2*a), L*.86);
  float sh = shade(vW, vec3(0,1,0)); vec3 k = mix(c*vec3(.44,.52,.60), c, sh); if (uTV > .5) k = mix(c*.62, c, sh)*vec3(1.55,1.18,1.10) + vec3(.03,.03,.02);
  o = vec4(mood(k, vW), 1.); m = vec4(0.); }"""
FS_RING = """
#version 430
in vec3 vW, vN, vU; layout(location=0) out vec4 o; layout(location=1) out vec4 m; uniform sampler2D uFans, uText; uniform float uT, uJump, uTA, uCheer, uStun;
""" + NOISE + LIGHT + """
uniform vec3 uSeat, uWall;
vec4 fan(float row, vec2 q, float lod){ float jit = h1(vec2(row, 3.)); float x = q.x/.54 + jit; float id = floor(x); float r = h1(vec2(id, row)); if (r < .045) return vec4(0.);
  float e = h1(vec2(id + 31.*floor(uT*.8 + r*9.), row + 5.)), st = h1(vec2(id + 7., row + 2.)) < uStun ? 3. : e < uCheer*.72 ? 1. : e < uCheer ? 2. : 0.;
  float hop = uJump*(st == 1. ? 1.4 : st == 3. ? 0. : .8)*max(0., sin(uT*(7.+4.*r) + r*40.))*.22, sway = st == 2. ? .10*sin(uT*5. + r*30.) : 0.; float v = (q.y - hop)/(1.02 + .12*r); if (v < 0. || v > 1.) return vec4(0.); vec2 c = vec2(floor(fract(r*77.7)*32.), st);
  vec2 l = clamp(vec2(fract(x) + sway*v, 1.-v), .02, .98); vec4 t = textureLod(uFans, (c + l)/vec2(32.,4.), lod); t.rgb *= .84 + .26*fract(r*991.); return t; }
vec4 meet(float row, float u, float v, vec3 D, vec3 O, vec3 T, float run, float lod){ float s = (row + .55 - v)*run/max(.05, dot(D, O)); if (s > .0) s = min(s, 4.); return fan(row, vec2(u + s*dot(D, T), (v - row)*.5 + s*D.y), lod); }
void main(){ int k = int(vU.z + .5); vec3 c = uWall; float u = vU.x, v = vU.y; float lum = 1.;
  if (k == 1) { float ais = abs(fract(u/15.)-.5)*15.; float lod = clamp(log2(max(fwidth(u)/.54, fwidth(v)/2.05*1.3)*96.), 0., 5.); vec4 f = vec4(0.);
    if (ais > .55) { float r = floor(v); vec3 D = normalize(vW - uEye), O = -normalize(vec3(vN.x, 0., vN.z)), T = vec3(-O.z, 0., O.x); float run = .5*abs(vN.y)/max(length(vN.xz), .01); vec3 seat = uSeat*(.55+.3*fract(v)); f.rgb = seat;
      for (int i=1; i>=-2; i--) { vec4 a = meet(r+float(i), u, v, D, O, T, run, lod); f.rgb = mix(f.rgb, a.rgb/max(a.a,.01), a.a); } }
    else f.rgb = vec3(.40,.38,.42)*(.7+.3*step(.5, fract(v*2.))); c = f.rgb*vec3(.93,.90,.94); float ff = clamp((lod-3.2)/1.8, 0., 1.); c *= mix(1., .78 + .44*h1(floor(vec2(u*1.8, v*1.0))), ff*.9); }
  else if (k == 2) { float t = u/uTA; vec4 a = texture(uText, vec2(t, 1.-v)); c = a.rgb; lum = 1.12; }
  else if (k == 3) { c = uWall*(.72 + .1*step(.5, fract(u/7.5))); float l = abs(fract(u/9.)-.5)*9.; if (l < .55 && v > .35 && v < .62) { c = vec3(.92,.96,1.); } }
  else if (k == 4) { float l = abs(fract(u/3.2)-.5)*3.2; c = l < 1.15 && v > .2 && v < .8 ? vec3(1.) : uWall*.5; lum = l < 1.15 ? 1.35 : 1.; }
  else if (k == 5) { c = uWall*(.46 + .16*step(.5, fract(u/2.4))); }
  vec3 n = normalize(vN); if (k == 0) c *= .72 + .28*step(0., n.y); vec3 w = vW; float d = length(uEye - vW); c = mix(c, vec3(.20,.24,.34), clamp((d-45.)/280., 0., .36)); if (uTV > .5) c = c*1.05;
  if (k != 4) c = mood(c*lum, w); else c = mix(c, c*vec3(.7,.8,.95), uDim*.4); o = vec4(c, 1.); m = vec4(0.); }"""
FS_SIMPLE = """
#version 430
in vec3 vW, vN, vU; layout(location=0) out vec4 o; layout(location=1) out vec4 m; uniform vec3 uCol; uniform int uKind; uniform sampler2D uTex; uniform float uId;
""" + LIGHT + """
void main(){ vec3 c = uCol; float a = 1.; vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n;
  if (uKind == 1) c = texture(uTex, vU.xy).rgb;
  if (uKind == 4) { c = texture(uTex, vU.xy).rgb*(.66 + .30*smoothstep(-.5, .55, dot(n, normalize(uSun + 1.2*normalize(uEye - vW))))); o = vec4(mood(c, vW), 1.); m = vec4(0.); return; }
  if (uKind == 3) { vec4 q = texture(uTex, vU.xy); if (q.a < .5) discard; c = q.rgb; }
  if (uKind == 2) { vec2 f = fwidth(vU.xy) + 1e-5; vec2 g = abs(fract(vU.xy)-.5); vec2 l = smoothstep(.5-.050-f, vec2(.5-.050)+f*.2, g); a = max(l.x, l.y)*.92; a = mix(a, .26, clamp(max(f.x,f.y)*1.6-.3, 0., 1.)); if (a < .03) discard; o = vec4(mood(vec3(.90,.93,.97), vW), a); m = vec4(0.); return; }
  float d = dot(n, uSun), lit = smoothstep(.02,.07,d)*shade(vW, n); vec3 k = mix(c*vec3(.60,.64,.76), c, lit) + c*.08*smoothstep(.8,.84,d)*lit; float rim = smoothstep(.62,.72,1.-max(0.,dot(n,normalize(uEye-vW))))*smoothstep(.1,.2,dot(n,uRim)); k += rim*vec3(.12,.15,.2);
  if (uTV > .5) k = c*(vec3(.36,.38,.44) + vec3(.9,.86,.78)*max(0.,d)); o = vec4(mood(k, vW), 1.); m = vec4(uId, 0., 0., 1.); }"""
FS_MARK = """
#version 430
in vec3 vW, vN, vU; layout(location=0) out vec4 o; layout(location=1) out vec4 m; uniform vec4 uCol; uniform int uKind; uniform float uW, uGo;
void main(){ float a;
  if (uKind == 0) { float r = length(vU.xy); float d = abs(r - 1.)/uW, f = fwidth(r)/uW; a = 1. - smoothstep(1.-f, 1.+f, d); a += .42*exp(-max(0., d-1.)*1.1); a += .10*step(r, 1.); if (atan(vU.y, vU.x)/6.28318+.5 > uGo) a = 0.; }
  else { float d = abs(vU.x), f = fwidth(vU.x); a = 1. - smoothstep(.34-f, .34+f, d); a += .45*exp(-max(0., d-.34)*6.)*(1.-smoothstep(.8,1.,d)); if (vU.y > uGo) a = 0.; }
  a *= uCol.a; if (a < .004) discard; vec3 c = mix(uCol.rgb, vec3(1.), .18*smoothstep(.8,1.,a)); o = vec4(c, min(a, 1.)); m = vec4(0.); }"""
FS_BLADE = """
#version 430
in vec3 vW, vN, vU; layout(location=0) out vec4 o; layout(location=1) out vec4 m; uniform vec3 uGrass; uniform float uWorn;
""" + NOISE + WORN + LIGHT + """
void main(){ float wo = worn(vW.xz); if (wo > .30 + .6*vU.z) discard; float st = smoothstep(.49,.51, abs(fract(vW.x/11.)-.5)*2.); vec3 c = mix(uGrass, vec3(.42,.36,.18), wo*.6)*(.83+.20*st)*mix(.62, 1.22, vU.y)*(.8+.42*vU.z); c = mix(c, vec3(.80,.86,.88)*mix(.80, 1.05, vU.y), chalk(vW.xz)*.9); float sh = shade(vW, vec3(0,1,0)); c = mix(c*vec3(.44,.52,.60), c, sh); o = vec4(mood(c, vW), 1.); m = vec4(0.); }"""
VS_D = "#version 430\nin vec3 pos; uniform mat4 VP, M; void main(){ gl_Position = VP*M*vec4(pos,1.); }"
FS_D = "#version 430\nvoid main(){}"
VS_BD = VS_BODY
FS_BD = """
#version 430
in vec3 vR, vN, vW, vRN; in vec2 vL; uniform int part, uLong; uniform float uSc, uHip; uniform vec3 uEyeJ;
void main(){ if (part == 0 && vL.x < (uLong == 1 ? 1.75 : .55) && vR.y > uHip - .02 && vR.y < uEyeJ.y - .27*uSc) discard; if (part == 0 && (vL.y > 1.3 || (vL.x < -.0 && vL.y > -.5 && vL.y < .5))) discard; if (part == 2 && vL.x > (uLong == 2 ? 1.86 : .70)) discard; if (part == 3 && vL.y > .76) discard; if (part == 4 && vL.y < 1.17) discard; if (part == 5 && vR.y > .095*uSc) discard; if (part == 6 && vL.x < 1.9) discard;
  if (part == 7 && vR.y - (uEyeJ.y + .054*uSc) - .95*min(0., vR.z - (uEyeJ.z - .02*uSc)) < 0.) discard; }"""


def look(eye, at, roll=0.0):
    f = np.array(at, float) - eye
    f /= np.linalg.norm(f)
    up = np.array([0, 1.0, 0])
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    a = math.radians(roll)
    r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)
    V = np.eye(4)
    V[0, :3], V[1, :3], V[2, :3] = r, u, -f
    V[:3, 3] = -V[:3, :3] @ np.array(eye, float)
    return V


def persp(fov, asp, n=.05, f=420):
    t = 1 / math.tan(math.radians(fov) / 2)
    return np.array([[t / asp, 0, 0, 0], [0, t, 0, 0], [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]])


class Cam:
    """fov = height of the picture in degrees."""

    def __init__(self, eye, at, fov=40, roll=0, near=.05):
        self.eye, self.at, self.fov, self.roll, self.near = np.array(eye, float), np.array(at, float), fov, roll, near

    def matrix(self, asp):
        return persp(self.fov, asp, self.near) @ look(self.eye, self.at, self.roll)

    def project(self, p, W, H):
        """World point to pixels, plus its distance. None behind the camera."""
        q = self.matrix(W / H) @ np.array([*p, 1.0])
        return None if q[3] <= 0 else ((q[0] / q[3] * .5 + .5) * W, (.5 - q[1] / q[3] * .5) * H, q[3])


def ring(x, z, r=.8, col='#ffffff', a=1.0, w=.10, go=1.0):
    return dict(k=0, x=x, z=z, r=r, col=col, a=a, w=w / r, go=go)


def beam(p, q, col='#ffffff', a=1.0, w=.16, go=1.0):
    """A line on the grass from p to q; go = how much of it is drawn so far."""
    return dict(k=1, p=p, q=q, col=col, a=a, w=w, go=go)


def relax_hands(pos, nor, lim, J, a=(38, 46), close=.30):
    """The hands of the body meshes lie flat with spread fingers. Bends the fingers at two joints and brings them together, like a runner's hand."""
    pos, nor = pos.astype('f8').copy(), nor.astype('f8').copy()
    for side, g in (('Left', 1.0), ('Right', -1.0)):
        F = np.array([g, 1, 1]); k = (lim[:, 0] > 1.95) & (pos[:, 0] * g > 0)
        if not k.any():
            continue
        P, N, w = pos[k] * F, nor[k] * F, J[ID[side + 'Hand']] * F
        d = P.mean(0) - w; d /= np.linalg.norm(d); V = np.linalg.svd(P - P.mean(0), full_matrices=False)[2]; back = V[2] * np.sign(V[2][1]); lat = np.cross(back, d); lat /= np.linalg.norm(lat); back = np.cross(d, lat)
        q = P - w; s, l, b = q @ d, q @ lat, q @ back; n = np.stack([N @ d, N @ lat, N @ back], 1); L = s.max(); u = np.clip((s - .46 * L) / (.2 * L), 0, 1); mid = np.median(l[s > .7 * L]); l = l + (mid - l) * close * u * u * (3 - 2 * u)
        s0 = s
        for at, an in ((.72 * L, a[1]), (.50 * L, a[0])):          # the outer joint first, then the knuckles carry it along
            t = np.radians(an) * np.clip((s0 - at + .012) / .024, 0, 1); c, si = np.cos(t), np.sin(t); f = s0 > at - .012
            s2, b2 = at + (s - at) * c + b * si, -(s - at) * si + b * c; s, b = np.where(f, s2, s), np.where(f, b2, b)
            n = np.stack([n[:, 0] * c + n[:, 2] * si, n[:, 1], -n[:, 0] * si + n[:, 2] * c], 1)
        pos[k] = (w + s[:, None] * d + l[:, None] * lat + b[:, None] * back) * F; nor[k] = (n[:, :1] * d + n[:, 1:2] * lat + n[:, 2:] * back) * F
    return pos.astype('f4'), nor.astype('f4')


def _fans(colours, seed=5, scarves=('#4b3f86', '#e2b33c', '#ffffff')):
    """32 little spectators, shoulders up, two tones each like the players. Four rows: sitting still, arms up, scarf held high, hands on the head."""
    rng = np.random.default_rng(seed)
    S = 3; px = kits._px
    im = Image.new('RGBA', (32 * 96 * S, 4 * 128 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skins = ['#e8b893', '#d39c74', '#b87d57', '#8a5a3c', '#f0c8a8', '#c98f6a']
    hairs = ['#1b1512', '#2c211b', '#4a3323', '#7a5a3a', '#8f8a86', '#15110f']
    for i in range(32):
        c, sk, hr = colours[i % len(colours)], skins[rng.integers(6)], hairs[rng.integers(6)]; sc = scarves[rng.integers(len(scarves))] if rng.random() < .45 else None; open_ = rng.random() < .7
        for row in range(4):
            ox, oy = i * 96 * S, row * 128 * S; dy = 14 if row in (1, 2) else 0          # raised arms need room above the head
            X = lambda a: ox + a * S
            Y = lambda a: oy + min(127.5, a + dy) * S
            arm = lambda pts, col, w=11: d.line([(X(a), Y(b)) for a, b in pts], fill=px(col, .88) + (255,), width=w * S, joint='curve')
            hand = lambda a, b: d.ellipse([X(a - 6), Y(b - 6), X(a + 6), Y(b + 6)], fill=px(sk) + (255,))
            if row == 1:
                w = 27 + 6 * rng.random()
                for sx in (-1, 1): arm([(48 + sx * 24, 66), (48 + sx * (w + 5), 36), (48 + sx * w, 2)], c); hand(48 + sx * w, -3)
            if row == 2:
                for sx in (-1, 1): arm([(48 + sx * 25, 66), (48 + sx * 37, 34), (48 + sx * 34, 6)], c)
            d.rounded_rectangle([X(16), Y(54), X(80), Y(150)], 18 * S, fill=px(c) + (255,)); d.rounded_rectangle([X(16), Y(54), X(36), Y(150)], 14 * S, fill=px(c, .76) + (255,))
            if sc and row != 2: d.rectangle([X(33), Y(53), X(63), Y(64)], fill=px(sc) + (255,)); d.rectangle([X(52), Y(60), X(62), Y(96)], fill=px(sc, .88) + (255,))
            d.rectangle([X(41), Y(44), X(55), Y(56)], fill=px(sk, .78) + (255,)); d.ellipse([X(33), Y(16), X(63), Y(53)], fill=px(sk) + (255,)); d.pieslice([X(33), Y(16), X(63), Y(53)], 100, 250, fill=px(sk, .8) + (255,)); d.pieslice([X(31), Y(12), X(65), Y(50)], 178, 362, fill=px(hr) + (255,))
            for sx in (-1, 1): d.ellipse([X(48 + sx * 7 - 2), Y(33), X(48 + sx * 7 + 2), Y(37)], fill=(30, 22, 22, 255))
            if row in (1, 2) and open_ or row == 3: d.ellipse([X(43), Y(41), X(53), Y(49)], fill=(90, 34, 36, 255))
            else: d.line([(X(44), Y(45)), (X(52), Y(45))], fill=px(sk, .55) + (255,), width=2 * S)
            if row == 2:
                q = sc or scarves[i % len(scarves)]; d.rectangle([X(8), Y(-5), X(88), Y(9)], fill=px(q) + (255,)); d.rectangle([X(8), Y(4), X(88), Y(9)], fill=px(q, .8) + (255,))
                for a in (20, 48, 76): d.rectangle([X(a - 4), Y(-5), X(a + 4), Y(9)], fill=px('#ffffff' if q != '#ffffff' else '#4b3f86') + (255,))
                hand(13, 2); hand(83, 2)
            if row == 3:
                for sx in (-1, 1): arm([(48 + sx * 27, 72), (48 + sx * 38, 42), (48 + sx * 16, 17)], c); hand(48 + sx * 13, 16)
    im = im.resize((32 * 96, 4 * 128), Image.LANCZOS)
    a = np.asarray(im).astype('f4') / 255
    a[..., :3] *= a[..., 3:]
    return a


def _flag_art(cols=('#f7f6fb', '#4b3f86', '#e2b33c')):
    """Four flags of our own in club colours, next to each other. No crest."""
    w, p, g = (kits._px(c) for c in cols); im = Image.new('RGB', (4 * 256, 160), w); d = ImageDraw.Draw(im)
    d.rectangle([0, 58, 255, 102], fill=p); d.rectangle([256, 80, 511, 160], fill=p); d.rectangle([256, 74, 511, 86], fill=g)
    d.rectangle([512, 0, 767, 160], fill=p); d.polygon([(512, 160), (560, 160), (768, 26), (768, 0), (720, 0), (512, 134)], fill=w)
    for k in range(5): d.rectangle([768 + k * 52, 0, 768 + k * 52 + 25, 160], fill=p)
    return im


class Player:
    def __init__(self, st, kit, name, num, body='slim', height=None, skin='#e6b08c', hair='#1b1411', beard=None, boot='#f4f6f8', puff=.012, curl=0, long=False, under=None, pants=None):
        """pants = colour of long trousers, for a coach or a photographer. long = the kit has long sleeves. under = colour of a tight long-sleeved shirt below a normal jersey."""
        self.st, self.k, self.name, self.num = st, kits.KITS[kit] if isinstance(kit, str) else kit, name, num
        self.body, self.rig, self.scale = body, Rig(body), (height or BODY[body]['h']) / BODY[body]['h']
        self.skin, self.hair, self.beard, self.boot, self.puff, self.curl, self.long = skin, hair, beard, boot, puff, curl, long or bool(under) or body == 'keeper'; self.under = under; self.pants = pants
        t = kits.shirt(self.k, name, num)
        self.tex = st.ctx.texture(t.size, 3, t.tobytes()); self.tex.build_mipmaps(); self.tex.anisotropy = 8
        q = np.asarray(kits.shorts_number(self.k, num)).astype('f4') / 255
        q[..., :3] *= q[..., 3:]
        self.stex = st.ctx.texture((256, 256), 4, (q * 255).astype('u1').tobytes()); self.stex.build_mipmaps(); self.stex.anisotropy = 8


class Stage:
    def __init__(self, W=1080, H=1920, samples=4, boards=('TACTICAL BREAKDOWN', 'MATCH ANALYSIS', 'WHO WOULD YOU BLAME?', 'SUBSCRIBE'),
                 fans=('#f6f5f3', '#f1eeea', '#fbfaf8', '#ebe9ee', '#f4f1ee', '#e6e3ec', '#d9d3dc', '#b9a9c9', '#5a4f93', '#33335a', '#efeaf4'), wall='#4a5270', seat='#2a3050', grass='#2b6f31', flags=('#f7f6fb', '#4b3f86', '#e2b33c')):
        self.W, self.H = W, H
        self.ctx = c = moderngl.create_standalone_context(backend='egl', require=430)
        self.asp = W / H
        mk = lambda n, comp, dt='f1': c.renderbuffer((W, H), comp, samples=samples, dtype=dt)
        self.fb = c.framebuffer([mk(0, 4), mk(1, 4)], c.depth_renderbuffer((W, H), samples=samples))
        self.t0, self.t1, self.td = c.texture((W, H), 4), c.texture((W, H), 4), c.depth_texture((W, H))
        self.out = c.framebuffer([self.t0, self.t1], self.td)
        self.SM = 4096
        self.sd = c.depth_texture((self.SM, self.SM)); self.sd.compare_func = '<='; self.sd.filter = (moderngl.LINEAR, moderngl.LINEAR); self.sd.repeat_x = self.sd.repeat_y = False
        self.sfb = c.framebuffer(depth_attachment=self.sd)
        P = lambda v, f: c.program(vertex_shader=v, fragment_shader=f)
        self.p = dict(body=P(VS_BODY, FS_BODY), bodyd=P(VS_BD, FS_BD), pitch=P(VS_W, FS_PITCH), ring=P(VS_W, FS_RING), simple=P(VS_W, FS_SIMPLE), mark=P(VS_W, FS_MARK), blade=P(VS_W, FS_BLADE), d=P(VS_D, FS_D))
        self.wall, self.seat, self.grass = kits.rgb(wall), kits.rgb(seat), kits.rgb(grass)
        self.worn = 1.0; self._bodies(); self._world(boards, fans); self._crowd_things(flags)

    # ------------------------------------------------------------ things that never change
    def _vao(self, prog, pos, nor, uvm, idx):
        c = self.ctx
        return c.vertex_array(self.p[prog], [(c.buffer(np.hstack([pos, nor, uvm]).astype('f4').tobytes()), '3f 3f 3f' if prog != 'd' else '3f 24x', *(['pos', 'nor', 'uvm'] if prog != 'd' else ['pos']))],
                              c.buffer(np.asarray(idx, 'u4').tobytes()), index_element_size=4)

    def _safe(self, prog, pos, nor, uvm, idx):
        """Like _vao, but leaves out what this shader does not use."""
        c, fmt, names = self.ctx, [], []
        have = set(self.p[prog])
        for n in ('pos', 'nor', 'uvm'):
            fmt.append('3f' if n in have else '12x')
            if n in have:
                names.append(n)
        return c.vertex_array(self.p[prog], [(c.buffer(np.hstack([pos, nor, uvm]).astype('f4').tobytes()), ' '.join(fmt), *names)], c.buffer(np.asarray(idx, 'u4').tobytes()), index_element_size=4)

    def _bodies(self):
        z, c = np.load(os.path.join(HERE, 'bodies.npz')), self.ctx
        self.geo = {}
        for b in BODY:
            for i, p in enumerate(PARTS):
                q = f'{b}_{p}_'
                if q + 'pos' not in z:
                    continue
                pos = z[q + 'pos']; nor = z[q + 'nor'].astype('f4') / 127; rest = z[q + 'rest'] if z[q + 'rest'].size else pos
                if p in ('skin', 'glove'):
                    pos, nor = relax_hands(pos, nor, z[q + 'lim'].astype('f4'), BODY[b]['J'], (22, 26) if p == 'glove' else (38, 46))
                data = np.hstack([pos, nor, rest, z[q + 'lim'].astype('f4'), z[q + 'si'].astype('f4'), z[q + 'sw'].astype('f4') / 255]).astype('f4')
                idx = z[q + 'idx'].astype('u4')
                cell = .004 if p == 'eye' else .017
                key = np.round(np.hstack([rest / cell, z[q + 'lim'].astype('f4') * 9])).astype('i4')
                _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
                tri = inv.reshape(-1)[idx].reshape(-1, 3)
                tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
                for lod, (vb, ib) in enumerate(((data, idx), (data[first], tri))):
                    vbo, ibo = c.buffer(vb.tobytes()), c.buffer(ib.astype('u4').tobytes())
                    for pr in ('body', 'bodyd'):
                        fmt, names = [], []
                        for n, f, by in (('pos', '3f', 12), ('nor', '3f', 12), ('rest', '3f', 12), ('lim', '2f', 8), ('bi', '4f', 16), ('bw', '4f', 16)):
                            have = n in self.p[pr]
                            fmt.append(f if have else f'{by}x')
                            if have:
                                names.append(n)
                        self.geo[b, i, lod, pr] = c.vertex_array(self.p[pr], [(vbo, ' '.join(fmt), *names)], ibo, index_element_size=4)

    def _world(self, boards, fans):
        c, rng = self.ctx, np.random.default_rng(3)
        # painterly noise for the grass
        a = np.zeros((1024, 1024), 'f4')
        import cv2
        for s, w in ((4, .5), (16, .3), (64, .2)):
            q = rng.random((1024 // s, 1024 // s)).astype('f4')
            q = cv2.GaussianBlur(np.tile(q, (3, 3)), (0, 0), 1.0)
            q = cv2.resize(q, (3072, 3072), interpolation=cv2.INTER_CUBIC)[1024:2048, 1024:2048]
            a += w * (q - q.mean()) / q.std()
        a = np.clip(.5 + .2 * a, 0, 1)
        self.noise = c.texture((1024, 1024), 1, (a * 255).astype('u1').tobytes()); self.noise.build_mipmaps(); self.noise.anisotropy = 8
        f = _fans(fans)
        self.fans = c.texture((f.shape[1], f.shape[0]), 4, (f * 255).astype('u1').tobytes()); self.fans.build_mipmaps(max_level=5)
        # boards: our own words
        F = ImageFont.truetype(os.path.join(kits.FONTS, 'Anton-Regular.ttf'), 92)
        cols = [('#16275c', '#ffffff'), ('#ffc800', '#10132a'), ('#101a3c', '#ffffff'), ('#ffffff', '#16275c')]
        ws = [int(F.getlength(b)) + 150 for b in boards]
        im = Image.new('RGB', (sum(ws), 128)); d = ImageDraw.Draw(im); x = 0
        for i, (b, w) in enumerate(zip(boards, ws)):
            bg, fg = cols[i % 4]
            d.rectangle([x, 0, x + w, 128], fill=bg); d.text((x + w / 2, 66), b, font=F, fill=fg, anchor='mm'); x += w
        self.text = c.texture(im.size, 3, im.tobytes(), alignment=1); self.text.build_mipmaps(); self.text.anisotropy = 8; self.textA = im.size[0] / 128 * 1.0
        q = np.array([[-90, 0, -70], [90, 0, -70], [90, 0, 70], [-90, 0, 70]], 'f4')
        self.vpitch = self._safe('pitch', q, np.tile([0, 1, 0], (4, 1)), np.zeros((4, 3)), [0, 2, 1, 0, 3, 2])
        # the bowl: a profile swept round the pitch. kind: 0 wall, 1 crowd, 2 words, 3 dark band with lamps, 4 floodlights, 5 roof
        prof = [((4.0, 0), (4.0, 1.0), 2), ((4.0, 1.0), (4.3, 1.0), 0), ((8.2, 0), (8.2, 1.9), 0), ((8.2, 1.9), (24, 12.6), 1), ((24, 12.6), (24, 14.6), 0), ((24, 14.6), (20.6, 14.2), 0), ((20.6, 14.2), (20.6, 16.1), 3),
                ((20.6, 16.1), (33, 26.6), 1), ((33, 26.6), (33, 28.4), 0), ((33, 28.4), (29.4, 28.0), 0), ((29.4, 28.0), (29.4, 29.8), 3), ((29.4, 29.8), (40, 40.4), 1), ((40, 40.4), (40, 42), 0), ((40, 42), (36.6, 41.7), 0),
                ((36.6, 41.7), (36.6, 43.2), 3), ((36.6, 43.2), (46, 53.6), 1), ((46, 53.6), (46, 58), 0), ((46, 58), (19, 61.5), 5), ((19, 61.5), (19, 62.6), 4), ((19, 62.6), (46, 62), 0)]
        pts, n, R = [], 14, 9.0
        hx, hz = 52.5, 34.0
        for cx, cz, a0 in ((hx - 2, hz - 2, 0), (-hx + 2, hz - 2, 90), (-hx + 2, -hz + 2, 180), (hx - 2, -hz + 2, 270)):
            for i in range(n + 1):
                an = math.radians(a0 + 90 * i / n)
                pts.append((cx, cz, math.cos(an), math.sin(an)))
        pts.append(pts[0])
        pos, nor, uvm, idx = [], [], [], []
        for (o0, y0), (o1, y1), kind in prof:
            u = 0.0
            sl = math.hypot(o1 - o0, y1 - y0)
            base = len(pos)
            for j, (cx, cz, dx, dz) in enumerate(pts):
                if j:
                    a, b = pts[j - 1], pts[j]
                    u += math.hypot((b[0] + b[2] * (o0 + 2)) - (a[0] + a[2] * (o0 + 2)), (b[1] + b[3] * (o0 + 2)) - (a[1] + a[3] * (o0 + 2)))
                v1 = (y1 - y0) / .5 if kind == 1 else 1.0
                ny, no = (o1 - o0) / sl, -(y1 - y0) / sl
                for o, y, v in ((o0, y0, 0), (o1, y1, v1)):
                    pos.append((cx + dx * (o + 2), y, cz + dz * (o + 2))); nor.append((dx * no, ny, dz * no)); uvm.append((u, v, kind))
            for j in range(len(pts) - 1):
                k = base + 2 * j
                idx += [k, k + 1, k + 2, k + 1, k + 3, k + 2]
        self.vring = self._safe('ring', np.array(pos), np.array(nor), np.array(uvm), idx)
        # goals and nets
        P0, N0, U0, I0, PN, NN, UN, IN = [], [], [], [], [], [], [], []

        def tube(a, b, r):
            a, b = np.array(a, float), np.array(b, float)
            d = (b - a) / np.linalg.norm(b - a); e = np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0]); e /= np.linalg.norm(e); g = np.cross(d, e)
            k = len(P0)
            for i in range(17):
                an = 2 * math.pi * i / 16; q = e * math.cos(an) + g * math.sin(an)
                for p in (a, b):
                    P0.append(p + q * r); N0.append(q); U0.append((0, 0, 0))
            for i in range(16):
                I0.extend([k + 2 * i, k + 2 * i + 1, k + 2 * i + 2, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2])

        def net(o, u, v, lu, lv):
            o, u, v = (np.array(q, float) for q in (o, u, v)); k = len(PN); A, B = 48, 20; nn = np.cross(u, v); nn /= np.linalg.norm(nn)
            for i in range(A + 1):
                for j in range(B + 1):
                    PN.append(o + u * i / A + v * j / B); NN.append(nn); UN.append((lu * i / A / .12, lv * j / B / .12, 0))
            for i in range(A):
                for j in range(B):
                    q = k + i * (B + 1) + j
                    IN.extend([q, q + 1, q + B + 1, q + 1, q + B + 2, q + B + 1])
        for s in (1, -1):
            X = 52.5 * s; g = 3.72
            tube((X, 0, -g), (X, 2.5, -g), .06); tube((X, 0, g), (X, 2.5, g), .06); tube((X, 2.5, -g - .06), (X, 2.5, g + .06), .06)
            D = 2.3 * s
            net((X + D, 0, -g), (0, 0, 2 * g), (-.35 * s, 2.45, 0), 2 * g, 2.5); net((X, 2.47, -g), (0, 0, 2 * g), (D - .35 * s, -.02, 0), 2 * g, 1.9)
            for zz in (-g, g):
                net((X, 0, zz), (D, 0, 0), (0, 2.46, 0), 2.3, 2.46)
        self.vgoal = self._safe('simple', np.array(P0), np.array(N0), np.array(U0), I0); self.vgoald = self._safe('d', np.array(P0), np.array(N0), np.array(U0), I0)
        self.netP, self.netN, self.netU = np.array(PN), np.array(NN), np.array(UN)
        self.netbuf = c.buffer(np.hstack([self.netP, self.netN, self.netU]).astype('f4').tobytes(), dynamic=True)
        self.vnet = c.vertex_array(self.p['simple'], [(self.netbuf, '3f 3f 3f', 'pos', 'nor', 'uvm')], c.buffer(np.array(IN, 'u4').tobytes()), index_element_size=4)
        # ball
        th, ph = np.meshgrid(np.linspace(0, math.pi, 25), np.linspace(0, 2 * math.pi, 49), indexing='ij')
        b = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1).reshape(-1, 3)
        uv = np.stack([ph / (2 * math.pi), th / math.pi, ph * 0], -1).reshape(-1, 3)
        ix = [k for i in range(24) for j in range(48) for k in (i * 49 + j, i * 49 + j + 1, (i + 1) * 49 + j, i * 49 + j + 1, (i + 1) * 49 + j + 1, (i + 1) * 49 + j)]
        self.vball, self.vballd = self._safe('simple', b * .115, b, uv, ix), self._safe('d', b * .115, b, uv, ix)
        self.btex = self._ball()
        self.vmark = {k: self._safe('mark', q, np.tile([0, 1, 0], (4, 1)), u, [0, 1, 2, 0, 2, 3]) for k, q, u in
                      ((0, np.array([[-1.5, 0, -1.5], [1.5, 0, -1.5], [1.5, 0, 1.5], [-1.5, 0, 1.5]]), np.array([[-1.5, -1.5, 0], [1.5, -1.5, 0], [1.5, 1.5, 0], [-1.5, 1.5, 0]])),
                       (1, np.array([[-1, 0, 0], [1, 0, 0], [1, 0, 1], [-1, 0, 1]]), np.array([[-1, 0, 0], [1, 0, 0], [1, 1, 0], [-1, 1, 0]])))}
        self.blade_at = None
        self.NB = 200000
        self.bladebuf = c.buffer(reserve=self.NB * 3 * 36, dynamic=True)
        have = self.p['blade']
        self.vblade = c.vertex_array(have, [(self.bladebuf, ' '.join('3f' if n in have else '12x' for n in ('pos', 'nor', 'uvm')), *[n for n in ('pos', 'nor', 'uvm') if n in have])])

    def _ball(self, dark='#c3273f', accent='#e9b23a'):
        """White ball with wide zigzag panels of our own."""
        w, h = 1024, 512
        y, x = np.mgrid[0:h, 0:w]
        th, ph = (y + .5) / h * math.pi, (x + .5) / w * 2 * math.pi
        d = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1)
        g = (1 + 5 ** .5) / 2
        I = np.array([v for a in (-1, 1) for b in (-g, g) for v in ((0, a, b), (a, b, 0), (b, 0, a))], float)
        I /= np.linalg.norm(I[0])
        q = d @ I.T
        o = np.sort(q, -1)
        ang = np.arccos(np.clip(o[..., -1], -1, 1))
        near = I[q.argmax(-1)]
        e = np.cross(near, [.3, .9, .2]); e /= np.linalg.norm(e, axis=-1, keepdims=True); f = np.cross(near, e)
        az = np.arctan2((d * e).sum(-1), (d * f).sum(-1))
        star = .27 + .10 * np.abs(((az / (2 * math.pi) * 5) % 1) - .5) * 2
        im = np.full((h, w, 3), 246, 'u1')
        im[(ang < star + .05)] = kits._px(accent); im[ang < star + .022] = kits._px(dark); im[ang < star - .055] = 246
        im[(o[..., -1] - o[..., -2]) < .010] = (150, 154, 168)
        t = self.ctx.texture((w, h), 3, im.tobytes()); t.build_mipmaps(); t.anisotropy = 8
        return t

    FLAG = (15, 7)
    def _crowd_things(self, flags):
        c, rng = self.ctx, np.random.default_rng(11); im = _flag_art(flags); self.ftex = c.texture(im.size, 3, im.tobytes(), alignment=1); self.ftex.build_mipmaps(); self.ftex.anisotropy = 8
        F = []
        for i in range(200):          # where the flags are: more behind the goals, in the lowest two stands
            end = i % 10 < 6; up = i % 10 in (1, 4, 8); o = rng.uniform(21, 31) if up else rng.uniform(9, 21); y = (16.1 + (o - 20.6) * .847 if up else 1.9 + (o - 8.2) * .677) + 1.25; s = 1 if i % 2 else -1; w = rng.uniform(1.9, 4.2)
            q = ((s * (52.5 + o), y, rng.uniform(-27, 27)), (-s, 0, 0)) if end else ((rng.uniform(-46, 46), y, s * (34 + o)), (0, 0, -s)); F.append((*q[0], *q[1], w, rng.uniform(0, 6.28), rng.uniform(1.7, 2.8), rng.integers(4)))
        self.flags_at = np.array(F); nu, nv = self.FLAG; n = len(F); g = np.arange((nu + 1) * (nv + 1)).reshape(nv + 1, nu + 1); one = np.concatenate([np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1), g.size + np.array([0, 1, 2, 1, 3, 2])]); one_n = g.size + 4          # the cloth, and four corners for the pole
        self.fbuf = c.buffer(reserve=n * one_n * 36, dynamic=True); self.vflag = c.vertex_array(self.p['simple'], [(self.fbuf, '3f 3f 3f', 'pos', 'nor', 'uvm')], c.buffer((one[None] + np.arange(n)[:, None] * one_n).astype('u4').tobytes()), index_element_size=4); self.nflag = len(one)
        P, N, I = [], [], []
        for ax in range(3):
            for sg in (-1, 1):
                n0 = np.zeros(3); n0[ax] = sg; u = np.roll(n0, 1); v = np.cross(n0, u); k = len(P); P += [(n0 + a * u + b * v) / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; N += [n0] * 4; I += [k, k + 1, k + 2, k, k + 2, k + 3]
        self.vbox, self.vboxd = (self._safe(q, np.array(P), np.array(N), np.zeros((len(P), 3)), I) for q in ('simple', 'd'))

    def _wave(self, t, amount):
        F = self.flags_at[:int(round(amount * len(self.flags_at)))]; nu, nv = self.FLAG; u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); b, n, w, ph, sp, art = F[:, :3], F[:, 3:6], F[:, 6], F[:, 7], F[:, 8], F[:, 9]
        a = .62 * np.sin(t * sp + ph); m = np.cos(t * sp + ph); side = np.stack([n[:, 2], 0 * w, -n[:, 0]], 1); p = side * np.sin(a)[:, None] + np.array([0, 1., 0]) * np.cos(a)[:, None]; e = -np.tanh(m * 3)[:, None] * (side * np.cos(a)[:, None] - np.array([0, 1., 0]) * np.sin(a)[:, None]); h = w * .62
        U, V = u[None], v[None]; W_ = w[:, None, None]; rip = .11 * W_ * U ** .8 * np.sin(U * 7 - t * 8.5 + ph[:, None, None] + V * 1.2); sag = -.16 * W_ * U * U * (1 - np.abs(np.tanh(m * 3)))[:, None, None] - .05 * W_ * U * U
        P = b[:, None, None] + p[:, None, None] * ((.9 + h[:, None, None] * (1 - V))[..., None]) + e[:, None, None] * (W_ * U * (.55 + .45 * np.abs(m))[:, None, None])[..., None] + n[:, None, None] * rip[..., None]; P[..., 1] += sag
        N = np.cross(np.gradient(P, axis=2), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; T = np.stack(np.broadcast_arrays((art[:, None, None] + .01 + .98 * U) / 4, V, 0 * V), -1); Q = np.concatenate([P, N, T], -1).reshape(len(F), -1, 9)
        k = (side + .3 * np.array([0, 1., 0])) * .035; top = b + p * (1.0 + h)[:, None]; pole = np.stack([np.hstack([c_, n, np.tile([.791, .5, 0], (len(F), 1))]) for c_ in (b - k, b + k, top - k, top + k)], 1); self.fbuf.write(np.concatenate([Q, pole], 1).astype('f4').tobytes()); return len(F) * self.nflag

    def sheet(self, im, nx=24, ny=24):
        """A loose piece of cloth with this picture (RGBA) on it; shoot(props=[('sheet', it, points)]) draws it, points = (ny+1, nx+1, 3), top left first."""
        c = self.ctx; tex = c.texture(im.size, 4, im.convert('RGBA').tobytes()); tex.build_mipmaps(); tex.anisotropy = 8; g = np.arange((nx + 1) * (ny + 1)).reshape(ny + 1, nx + 1); ix = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1); b = c.buffer(reserve=g.size * 36, dynamic=True); ib = c.buffer(ix.astype('u4').tobytes())
        u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); return dict(tex=tex, buf=b, uv=np.stack([u, v, 0 * u], -1), vao=c.vertex_array(self.p['simple'], [(b, '3f 3f 3f', 'pos', 'nor', 'uvm')], ib, index_element_size=4), vaod=c.vertex_array(self.p['d'], [(b, '3f 24x', 'pos')], ib, index_element_size=4))

    def player(self, *a, **k):
        return Player(self, *a, **k)

    def _blades(self, eye, at, far, round_=None):
        if round_ is not None:          # a far camera with a long lens: blades in a circle round a place
            eye = (round_[0], 0, round_[1])
        d = np.array([at[0] - eye[0], at[2] - eye[2]]) if round_ is None else np.array(round_[4:6], float); d = d / (np.linalg.norm(d) + 1e-6)
        key = (round(eye[0] / 1.5), round(eye[2] / 1.5), round(math.atan2(d[1], d[0]) * (3 if round_ is None else 40)), far, round_ is not None)
        if key == self.blade_at:
            return
        self.blade_at = key
        eye = (key[0] * 1.5, 0, key[1] * 1.5); an = key[2] / (3 if round_ is None else 40); d = np.array([math.cos(an), math.sin(an)])
        # blades live on a fixed grid of the pitch, so they never move when the patch does
        n = self.NB; r = np.random.default_rng(1)
        g = .034
        R = far
        gx, gz = np.meshgrid(np.arange(math.floor((eye[0] - R) / g), math.ceil((eye[0] + R) / g)), np.arange(math.floor((eye[2] - R) / g), math.ceil((eye[2] + R) / g)))
        gx, gz = gx.ravel(), gz.ravel()
        h = lambda k: np.modf(np.abs(np.sin(gx * 12.9898 + gz * 78.233 + k) * 43758.5453))[0]
        x, z = (gx + h(1)) * g, (gz + h(2)) * g
        vx, vz = x - eye[0], z - eye[2]; rr = np.hypot(vx, vz); co = (vx * d[0] + vz * d[1]) / (rr + 1e-6)
        if round_ is not None: side = np.abs(-vx * d[1] + vz * d[0]); ok = (rr < R) & (side < round_[3])
        else: ok = (rr < R) & (co > .45)
        ok &= h(5) < (1 if round_ is not None else np.clip(1.25 - rr / R, .12, 1))
        x, z, rr = x[ok], z[ok], rr[ok]; q1, q2, q3, q4 = (h(k)[ok] for k in (3, 4, 6, 7))
        if len(x) > n:
            s = np.argsort(rr)[:n]; x, z, rr, q1, q2, q3, q4 = (v[s] for v in (x, z, rr, q1, q2, q3, q4))
        if round_ is not None: w, rr = .0075 + 0 * rr, rr * .55
        else: w = .0034 + .0013 * rr
        H = .036 * (.55 + .8 * q1) * np.clip((R - rr) / (R * .45), 0, 1); a = q2 * 6.283
        ux, uz = np.cos(a) * w, np.sin(a) * w; tx, tz = (q3 - .5) * .035, (q4 - .5) * .035
        O = np.zeros((len(x), 3, 9), 'f4')
        O[:, 0, :3] = np.stack([x - ux, x * 0, z - uz], 1); O[:, 1, :3] = np.stack([x + ux, x * 0, z + uz], 1); O[:, 2, :3] = np.stack([x + tx, H, z + tz], 1)
        O[:, :, 4] = 1; O[:, 2, 7] = 1; O[:, :, 8] = q4[:, None]
        self.bladebuf.write(O.tobytes()); self.nblade = len(x) * 3

    # ------------------------------------------------------------ one picture
    def shoot(self, cam, people=(), ball=None, spin=(0, 0, 0), marks=(), t=0.0, jump=0.0, dim=0.0, spot=None, sun=(.45, .80, .42), rim=None, grass=0, turf=None, net=None, tv=False, focus=None, hide_head=None, lod=11.0, cheer=.30, stun=0.0, flags=0.0, props=()):
        """people = [(player, x, z, yaw in radians, pose[, y])]. Returns RGB, a mask of the players and ball, and the depth in metres.
        spot = (x, z, radius): stays bright while dim darkens the rest. net = (point, strength). grass = metres of real blades in front of a low camera. hide_head = the player whose eyes we look through.
        cheer, stun = how much of the crowd has its arms up, or its hands on its head. flags = how many flags wave (0 to 1). props = [('box', 4x4 matrix, colour)] or [('sheet', sheet(...), points)]."""
        c, W, H = self.ctx, self.W, self.H
        VP = cam.matrix(self.asp)
        sun = np.array(sun, float); sun /= np.linalg.norm(sun)
        f = np.array(cam.at) - cam.eye; f /= np.linalg.norm(f)
        rim = np.array(rim if rim is not None else (f[0] * .8 - f[2] * .5, .55, f[2] * .8 + f[0] * .5)); rim /= np.linalg.norm(rim)
        fc = np.array(focus if focus is not None else (cam.at[0], 0, cam.at[2]), float); fc = np.array([fc[0], 0, fc[-1]])
        R = float(np.clip(np.linalg.norm(cam.eye - fc) * .85, 5, 46))
        LV = look(fc + sun * 90, fc)
        L = np.array([[1 / R, 0, 0, 0], [0, 1 / R, 0, 0], [0, 0, -1 / 90, -90 / 90], [0, 0, 0, 1]]) @ LV
        put = lambda m: np.asarray(m, 'f4').T.tobytes()
        spotv = (*(spot or (0, 0, 0)), 1.0 if spot else 0.0)
        posed = []
        for q in people:
            p, x, z, yaw, pose = q[:5]
            M = p.rig.solve(x, z, yaw, pose, p.scale, q[5] if len(q) > 5 else 0.0)
            p.world = p.rig.world
            d = float(np.linalg.norm(np.array([x, 1, z]) - cam.eye))
            posed.append((p, M, d))
        eye = np.eye(4)
        Mb = np.eye(4)
        if ball is not None:
            from rig import _e
            Mb[:3, :3] = _e(*spin); Mb[:3, 3] = ball
        # shadows
        self.sfb.use(); self.sfb.clear(); c.enable_only(moderngl.DEPTH_TEST)
        g = self.p['d']; g['VP'].write(put(L)); g['M'].write(put(eye)); self.vgoald.render()
        if ball is not None:
            g['M'].write(put(Mb)); self.vballd.render()
        for k in props:
            if k[0] == 'sheet':
                P = np.asarray(k[2], 'f8'); N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; k[1]['buf'].write(np.concatenate([P, N, k[1]['uv']], -1).astype('f4').tobytes()); g['M'].write(put(eye)); k[1]['vaod'].render()
            else: g['M'].write(put(k[1])); self.vboxd.render()
        self._people(posed, 'bodyd', L, lod=0.0 if False else None, eye=cam.eye)
        # picture
        self.fb.use(); self.fb.clear(.035, .05, .105, 1.0, depth=1.0)
        c.enable_only(moderngl.DEPTH_TEST)
        self.sd.use(0); self.noise.use(1); self.fans.use(2); self.text.use(3)

        def common(n):
            q = self.p[n]
            for k, v in (('VP', put(VP)), ('uLight', put(L)), ('M', put(eye))):
                if k in q:
                    q[k].write(v)
            for k, v in (('uSun', tuple(sun)), ('uEye', tuple(cam.eye)), ('uRim', tuple(rim)), ('uShadow', 0), ('uDim', dim), ('uSoft', .0055 / R), ('uTV', float(tv)), ('uSpot', spotv), ('uGrass', self.grass), ('uN', 1), ('uWorn', self.worn)):
                if k in q:
                    q[k].value = v
            return q
        q = common('ring'); q['uFans'].value = 2; q['uText'].value = 3; q['uT'].value = t; q['uJump'].value = jump; q['uCheer'].value = cheer; q['uStun'].value = stun; q['uTA'].value = self.textA; q['uSeat'].value = self.seat; q['uWall'].value = self.wall
        self.vring.render()
        common('pitch'); self.vpitch.render()
        if grass or turf:
            self._blades(cam.eye, cam.at, turf[2] if turf else grass, (*turf, cam.at[0] - cam.eye[0], cam.at[2] - cam.eye[2]) if turf else None); common('blade'); self.vblade.render(vertices=self.nblade)
        if marks:
            c.enable(moderngl.BLEND); self.fb.depth_mask = False; q = common('mark'); c.disable(moderngl.DEPTH_TEST) if False else None
            for m in marks:
                M = np.eye(4)
                if m['k'] == 0:
                    M[0, 0] = M[2, 2] = m['r']; M[:3, 3] = (m['x'], .035, m['z']); q['uW'].value = m['w']
                else:
                    a, b = np.array(m['p'], float), np.array(m['q'], float); d = b - a; n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-6)
                    M[:3, 0] = (n[0] * m['w'], 0, n[1] * m['w']); M[:3, 2] = (d[0], 0, d[1]); M[:3, 3] = (a[0], .04, a[1])
                q['M'].write(put(M)); q['uKind'].value = m['k']; q['uCol'].value = (*kits.rgb(m['col']), m['a']); q['uGo'].value = m['go']; self.vmark[m['k']].render()
            self.fb.depth_mask = True; c.disable(moderngl.BLEND)
        c.enable_direct(0x809E)      # soft edges where cloth ends
        common('body'); self._people(posed, 'body', VP, eye=cam.eye, lod=lod, hide=hide_head)
        c.disable_direct(0x809E)
        q = common('simple'); q['uKind'].value = 0; q['uCol'].value = (.96, .97, .99); q['uId'].value = 0.0; self.vgoal.render()
        if ball is not None:
            q['M'].write(put(Mb)); q['uKind'].value = 1; q['uId'].value = 1.0; self.btex.use(4); q['uTex'].value = 4; self.vball.render(); q['M'].write(put(eye))
        if flags > 0:
            q['uKind'].value = 4; q['uId'].value = 0.0; self.ftex.use(4); q['uTex'].value = 4; n = self._wave(t, min(1.0, flags)); self.vflag.render(vertices=n)
        for k in props:
            if k[0] == 'sheet': q['uKind'].value = 3; q['uId'].value = 1.0; k[1]['tex'].use(4); q['uTex'].value = 4; k[1]['vao'].render()
            else: q['uKind'].value = 0; q['uCol'].value = kits.rgb(k[2]); q['uId'].value = 1.0; q['M'].write(put(k[1])); self.vbox.render(); q['M'].write(put(eye))
        P = self.netP.copy()
        if net:
            (n0, amt) = net; d2 = ((P - np.array(n0)) ** 2).sum(1); P += (np.exp(-d2 / .55) * amt)[:, None] * np.array([np.sign(n0[0]), .25, 0])
        self.netbuf.write(np.hstack([P, self.netN, self.netU]).astype('f4').tobytes())
        c.enable(moderngl.BLEND); self.fb.depth_mask = False; q['uKind'].value = 2; self.vnet.render(); self.fb.depth_mask = True; c.disable(moderngl.BLEND)
        c.copy_framebuffer(self.out, self.fb)
        img = np.frombuffer(self.t0.read(), 'u1').reshape(H, W, 4)[::-1, :, :3].copy()
        mask = np.frombuffer(self.t1.read(), 'u1').reshape(H, W, 4)[::-1, :, 0].copy()
        z = np.frombuffer(self.td.read(), 'f4').reshape(H, W)[::-1]
        n, fr = cam.near, 420
        depth = 2 * n * fr / (fr + n - (z * 2 - 1) * (fr - n))
        return img, mask, depth

    def _people(self, posed, pr, VP, eye, lod=None, hide=None):
        q = self.p[pr]
        q['VP'].write(np.asarray(VP, 'f4').T.tobytes())
        for p, M, d in posed:
            k, B = p.k, BODY[p.body]; s = B['h'] / 1.83; J = B['J']; ey = B['eye']
            q['B'].write(M.transpose(0, 2, 1).astype('f4').tobytes())
            U = dict(uPuff=p.puff, uCurl=float(p.curl), uEyeJ=ey, uSc=s, uHip=B['hip'], uArmY=float(J[ID['LeftArm']][1]), uLong=2 if p.body == 'keeper' else int(p.long))
            if pr == 'body':
                p.tex.use(5); p.stex.use(6)
                pad = lambda L, n=4: (list(L) + [(0, 0, 0, 0)] * n)[:n]
                U.update(uKit=5, uNumS=6, uBeard=int(bool(p.beard)), uSkin=kits.rgb(p.skin), uHair=kits.rgb(p.hair), uBeardC=kits.rgb(p.beard or p.hair), uCollar=kits.rgb(k['collar']), uCuff=kits.rgb(k['cuff']), uSleeve=kits.rgb(p.under or k['shirt']), uUnder=int(bool(p.under)), uPantsOn=int(bool(p.pants)), uPants=kits.rgb(p.pants or p.skin),
                         uHoop=kits.rgb(k.get('hoop', k['shirt'])), uSide=kits.rgb(k.get('side') or k.get('shorts_side') or k['shirt']), uTrim=kits.rgb(k.get('shorts_edge', k['shorts'])), uCuffW=k.get('cuff_w', .03),
                         uNeck=(float(J[4][1]), float(J[4][2])), uHeadZ=((B['head'][0][2] + B['head'][1][2]) / 2, 0.0), uLegZ=float(J[ID['LeftUpLeg']][2]) + .01, uId=1.0)
                q['uHoops'].value = pad([(a, b, 0, 0) for a, b in k.get('hoops', [])]); q['uBand'].value = pad([(a, b, 0, 0) for a, b, _ in k.get('bands', [])]); q['uBandC'].value = pad([(*kits.rgb(cc), 0) for *_, cc in k.get('bands', [])])
            for n, v in U.items():
                if n in q:
                    q[n].value = v
            L = 1 if (lod is None or d > lod) else 0
            col = dict(skin=p.skin, eye='#fff', shirt=k['shirt'], shorts=k['shorts'], sock=k['sock'], boot=p.boot, glove=k.get('glove', '#f4f4f4'), hair=p.hair)
            for i, n in enumerate(PARTS):
                g = self.geo.get((p.body, i, L, pr))
                if g is None or (n == 'hair' and p.puff < 0) or (hide is p and n in ('eye', 'hair')):
                    continue
                q['part'].value = i
                if pr == 'body':
                    q['uCol'].value = kits.rgb(col[n]) if n != 'eye' else (1, 1, 1)
                    q['uSideOn'].value = (1.0 if k.get('side') else 0.0) if n == 'shirt' else (1.0 if k.get('shorts_side') else -1.0 if k.get('shorts_edge') else 0.0)
                g.render()
