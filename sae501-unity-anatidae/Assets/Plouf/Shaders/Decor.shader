// Décor des niveaux : couleur des sommets (export Blender) × texture de la matière de chaque face (carrelage, cuivre,
// briques...), éclairage précalculé (lightmaps directionnelles : le relief des textures accroche la lumière),
// reflets des sondes cuites (porcelaine, cuivre, carrelage), caustiques sous l'eau, émission (lampes, néons).
// La matière de la face et sa profondeur sous l'eau sont dans le 3e calque de coordonnées (export_unity.ecrire_matieres) :
//   u = n° de la matière (+ 32 si la face a des coordonnées de texture), v = mètres d'eau au-dessus.
// Faces sans coordonnées : texture projetée sur les deux axes qui regardent le plus la face (« biplanaire »).
// Pensé pour la borne (WebGL, pas de carte graphique) : tout l'éclairage est cuit ; 5 à 7 lectures de texture par pixel.
Shader "Plouf/Decor"
{
    Properties
    {
        [NoScaleOffset] _Couleurs ("Matières : couleur (tableau)", 2DArray) = "" {}
        [NoScaleOffset] _Reliefs ("Matières : relief (tableau)", 2DArray) = "" {}
        [NoScaleOffset] _Caustiques ("Caustiques", 2D) = "black" {}
        _Emission ("Force de l'émission", Range(0, 12)) = 4
        _ForceCaustiques ("Caustiques", Range(0, 3)) = 1
        _Reflets ("Reflets", Range(0, 2)) = 1
        _ForceRelief ("Relief", Range(0, 2)) = 1
        _Eclats ("Reflets brillants des lampes", Range(0, 3)) = 1
        [Toggle(FONDU_PROCHE)] _FonduProche ("S'efface en pointillés près de la caméra", Float) = 0
        _Proche ("Distance du fondu (m)", Float) = 3
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" }
        LOD 300

        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma require 2darray
            #pragma multi_compile _ LIGHTMAP_ON
            #pragma multi_compile _ DIRLIGHTMAP_COMBINED
            #pragma multi_compile_fog
            #pragma shader_feature_local _ FONDU_PROCHE
            #include "PloufCommun.cginc"
            #include "UnityLightingCommon.cginc"
            #include "Matieres.cginc"

            Texture2DArray _Couleurs;
            Texture2DArray _Reliefs;
            SamplerState sampler_Couleurs;
            sampler2D _Caustiques;
            half _Emission, _ForceCaustiques, _Reflets, _ForceRelief, _Proche, _Eclats;
            // bouts de tuyaux où l'objet ne se dessine pas (réglés par objet, rayon 0 : aucun) : l'écume de la cuvette qui
            // tourne ne doit pas se voir en travers des bouches des tuyaux (voir Tourbillon.cs)
            float4 _TrouA0, _TrouB0, _TrouA1, _TrouB1;
            float _TrouRayon;
            float DansTrou(float3 p, float3 a, float3 b)
            {
                float3 ab = b - a;
                float t = dot(p - a, ab) / max(dot(ab, ab), 1e-4);
                return (t >= 0 && t <= 1 && distance(p, a + ab * t) < _TrouRayon) ? 1 : 0;
            }
            // absorption de la lumière par l'eau (par mètre, r g b) : sous la séparation (y) et au-dessus
            // (Tout à l'égout : canal vert en bas, cuvette bleue en haut) ; réglées par EclairageNiveau
            half4 _PloufAbsorptionBas, _PloufAbsorptionHaut;
            float _PloufSeparationEau;

            struct appdata
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 color : COLOR;
                float2 uv0 : TEXCOORD0;
                float2 uv1 : TEXCOORD1;
                float2 uv2 : TEXCOORD2;
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 uv : TEXCOORD0;       // xy : coordonnées de la matière (divisées par l'échelle), zw : lightmap
                float4 monde : TEXCOORD1;    // xyz : position, w : profondeur sous l'eau
                float4 normale : TEXCOORD2;  // xyz : normale, w : tranche de la matière
                half4 couleur : TEXCOORD3;   // rgb : couleur (linéaire), a : émission
                half4 sale : TEXCOORD4;      // rgb : salissure (linéaire), a : lissé
                float4 reglages : TEXCOORD5; // x : relief, y : métal, z : reflet, w : 1 / échelle (projection) ou 0 (coordonnées)
                UNITY_FOG_COORDS(6)
            };

            v2f vert(appdata v)
            {
                v2f o;
                float4 monde = mul(unity_ObjectToWorld, v.vertex);
                o.pos = mul(UNITY_MATRIX_VP, monde);
                int code = (int)(v.uv2.x + 0.5);
                bool avecUV = code >= 32;
                int m = min(avecUV ? code - 32 : code, PLOUF_NB_MATIERES - 1);
                float4 m0 = PLOUF_M0[m];
                float4 m1 = PLOUF_M1[m];
                float4 m2 = PLOUF_M2[m];
                o.uv.xy = avecUV ? v.uv0 / m0.yz : float2(0, 0);
                o.uv.zw = v.uv1 * unity_LightmapST.xy + unity_LightmapST.zw;
                o.monde = float4(monde.xyz, v.uv2.y);
                o.normale = float4(UnityObjectToWorldNormal(v.normal), m);
                o.couleur = half4(GammaToLinearSpace(v.color.rgb), v.color.a);
                o.sale = half4(GammaToLinearSpace(m1.rgb), m1.a);
                o.reglages = float4(m2.x * _ForceRelief, m2.y, m2.z, avecUV ? 0.0 : 1.0 / m0.y);
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                float3 N = normalize(i.normale.xyz);
                float tranche = floor(i.normale.w + 0.5);
                // dérivées calculées hors des branches (lectures de texture avec gradients explicites)
                float3 dmx = ddx(i.monde.xyz), dmy = ddy(i.monde.xyz);
                float2 duvx = ddx(i.uv.xy), duvy = ddy(i.uv.xy);

                half4 c, r;
                float3 Nm;
                if (i.reglages.w == 0)
                {
                    // coordonnées de texture (carreaux, tuyaux, briques du canal)
                    float3 t = float3(i.uv.xy, tranche);
                    c = _Couleurs.SampleGrad(sampler_Couleurs, t, duvx, duvy);
                    r = _Reliefs.SampleGrad(sampler_Couleurs, t, duvx, duvy);
                    // repère tangent tiré des dérivées écran (pas de tangentes dans le maillage)
                    float3 p2 = cross(dmy, N), p1 = cross(N, dmx);
                    float3 T = p2 * duvx.x + p1 * duvy.x;
                    float3 B = p2 * duvx.y + p1 * duvy.y;
                    float k = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-24));
                    half2 d = half2(r.a * 2 - 1, 1 - r.g * 2) * i.reglages.x;   // v de l'image va vers le bas
                    Nm = normalize(N + (T * d.x + B * d.y) * k);
                }
                else
                {
                    // projection sur les deux axes qui regardent le plus la face (biplanaire) : axe principal A, axe médian B ;
                    // le plan perpendiculaire à l'axe a a pour coordonnées (a.zxy, a.yzx) : X -> (y, z), Y -> (z, x), Z -> (x, y)
                    float3 p = i.monde.xyz * i.reglages.w;
                    float3 gx = dmx * i.reglages.w, gy = dmy * i.reglages.w;
                    float3 n = abs(N);
                    float3 axA = (n.x > n.y && n.x > n.z) ? float3(1, 0, 0) : (n.y > n.z) ? float3(0, 1, 0) : float3(0, 0, 1);
                    float3 axMin = (n.x < n.y && n.x < n.z) ? float3(1, 0, 0) : (n.y < n.z) ? float3(0, 1, 0) : float3(0, 0, 1);
                    float3 axB = float3(1, 1, 1) - axA - axMin;
                    float2 w = float2(dot(n, axA), dot(n, axB));
                    w = saturate((w - 0.5773) / (1.0 - 0.5773));
                    w = w * w * w * w;
                    w /= max(w.x + w.y, 1e-4);
                    float3 uA = axA.zxy, vA = axA.yzx;
                    float3 tA = float3(dot(p, uA), dot(p, vA), tranche);
                    float2 gAx = float2(dot(gx, uA), dot(gx, vA)), gAy = float2(dot(gy, uA), dot(gy, vA));
                    c = _Couleurs.SampleGrad(sampler_Couleurs, tA, gAx, gAy) * w.x;
                    half4 rA = _Reliefs.SampleGrad(sampler_Couleurs, tA, gAx, gAy);
                    r = rA * w.x;
                    float3 pert = (uA * (rA.a * 2 - 1) + vA * (1 - rA.g * 2)) * w.x;
                    UNITY_BRANCH
                    if (w.y > 0.02)
                    {
                        float3 uB = axB.zxy, vB = axB.yzx;
                        float3 tB = float3(dot(p, uB), dot(p, vB), tranche);
                        float2 gBx = float2(dot(gx, uB), dot(gx, vB)), gBy = float2(dot(gy, uB), dot(gy, vB));
                        c += _Couleurs.SampleGrad(sampler_Couleurs, tB, gBx, gBy) * w.y;
                        half4 rB = _Reliefs.SampleGrad(sampler_Couleurs, tB, gBx, gBy);
                        r += rB * w.y;
                        pert += (uB * (rB.a * 2 - 1) + vB * (1 - rB.g * 2)) * w.y;
                    }
                    // la normale de la texture penche la normale de la face (dans le plan de la face)
                    pert -= N * dot(pert, N);
                    Nm = normalize(N + pert * i.reglages.x);
                }

                half3 albedo = i.couleur.rgb * c.rgb * 2;
                albedo = lerp(albedo, i.sale.rgb, c.a);
                half lisse = saturate(r.r * i.sale.a);
                half ao = r.b;
                half metal = i.reglages.y;

                // --- lumière qui arrive (cuite) ---
                // direction d'où vient l'essentiel de la lumière (lightmap directionnelle) et à quel point elle est
                // concentrée (0 : lumière diffuse de partout, 1 : une seule source) : sert aux reflets brillants plus bas
                half3 lum;
                half3 dirLum = half3(0, 1, 0);
                half concentre = 0;
                #ifdef LIGHTMAP_ON
                    lum = DecodeLightmap(UNITY_SAMPLE_TEX2D(unity_Lightmap, i.uv.zw));
                    #ifdef DIRLIGHTMAP_COMBINED
                        half4 dir = UNITY_SAMPLE_TEX2D_SAMPLER(unity_LightmapInd, unity_Lightmap, i.uv.zw);
                        lum = DecodeDirectionalLightmap(lum, dir, Nm);
                        dirLum = dir.xyz * 2 - 1;
                        concentre = length(dirLum);
                        dirLum /= max(concentre, 1e-3);
                    #endif
                #else
                    lum = ShadeSH9(half4(Nm, 1)) + _LightColor0.rgb * saturate(dot(Nm, _WorldSpaceLightPos0.xyz));
                    dirLum = _WorldSpaceLightPos0.xyz;
                    concentre = 0.6;
                #endif
                lum = PloufAssagir(lum);

                // --- caustiques : la lumière qui traverse les vaguelettes se concentre en filets qui dansent ---
                // profondeur : < 0 dans les tuyaux pleins (caustiques, mais la lumière vient des néons, pas de la surface)
                half prof = abs(i.monde.w);
                UNITY_BRANCH
                if (i.monde.w > 0.02)
                {
                    half3 absorption = i.monde.y < _PloufSeparationEau ? _PloufAbsorptionBas.rgb : _PloufAbsorptionHaut.rgb;
                    lum *= exp2(-absorption * i.monde.w);
                }
                float2 pc = i.monde.xz * 0.085;
                float2 pcx = float2(dmx.x, dmx.z) * 0.085, pcy = float2(dmy.x, dmy.z) * 0.085;
                UNITY_BRANCH
                if (prof > 0.02)
                {
                    float t = _Time.y;
                    half a = tex2Dgrad(_Caustiques, pc + float2(t * 0.031, t * 0.019), pcx, pcy).r;
                    half b = tex2Dgrad(_Caustiques, pc * 1.21 + float2(-t * 0.024, t * 0.027), pcx * 1.21, pcy * 1.21).g;
                    half k = min(a, b);
                    half force = saturate(prof * 0.7) * exp2(-prof * 0.05) * saturate(Nm.y * 0.7 + 0.3) * _ForceCaustiques;
                    lum *= 1 + force * (k * 3.2 - 0.35);
                }

                // --- reflets (sonde cuite, projetée sur la boîte de la pièce) ---
                float3 V = normalize(_WorldSpaceCameraPos - i.monde.xyz);
                half nv = saturate(dot(Nm, V));
                half rugueux = 1 - lisse;
                half3 f0 = lerp(half3(0.04, 0.04, 0.04), albedo, metal);
                half3 env = PloufReflet(i.monde.xyz, reflect(-V, Nm), rugueux);
                // pas de reflet brillant dans les coins sombres (la sonde ne voit pas l'ombre)
                half lumiere = dot(lum, half3(0.3, 0.55, 0.15));
                half occSpec = saturate(lumiere * 1.6 + 0.08) * ao;
                half3 spec = env * PloufEnvBRDF(f0, rugueux, nv) * (i.reglages.z * _Reflets * occSpec);

                // --- éclats : reflet brillant de la lumière cuite (fenêtre, néons, lampes du canal), dans la direction de
                // la lightmap directionnelle : la porcelaine, le cuivre et les briques mouillées brillent sans lumière en temps réel
                half3 H = normalize(dirLum + V);
                // reflet large (la direction de la lightmap est une moyenne, à basse résolution : un reflet trop
                // serré en montrerait les facettes) et plafonné (le cuivre à côté d'un néon ne doit pas tout brûler)
                half puissance = exp2(lisse * 4.5 + 2);   // 4 (mat) à ~90 (porcelaine)
                half3 fH = f0 + (1 - f0) * pow(1 - saturate(dot(H, V)), 5);
                half eclat = pow(saturate(dot(Nm, H)), puissance) * (puissance + 8) * 0.0625
                           * concentre * concentre * saturate(dot(Nm, dirLum) * 4);
                spec += min(lum * fH * (eclat * i.reglages.z * _Eclats * ao), 2.5);

                half3 col = albedo * (1 - metal) * lum * ao + spec + albedo * (i.couleur.a * _Emission);

                #ifdef FONDU_PROCHE
                    // profondeur devant la caméra, pas distance : un anneau (rayon 4,4 m) qu'on traverse restait
                    // tout le passage dans la bande du fondu, en pointillés ; là il s'efface en 4 images
                    float loin = dot(i.monde.xyz - _WorldSpaceCameraPos, -UNITY_MATRIX_V[2].xyz);
                    clip(saturate((loin - _Proche * 0.5) / (_Proche * 0.5)) - PloufTrame(i.pos.xy));
                #endif
                if (_TrouRayon > 0)
                    clip(0.5 - DansTrou(i.monde.xyz, _TrouA0.xyz, _TrouB0.xyz) - DansTrou(i.monde.xyz, _TrouA1.xyz, _TrouB1.xyz));
                UNITY_APPLY_FOG(i.fogCoord, col);
                return half4(col, 1);
            }
            ENDCG
        }

        // ombres (seulement si une lumière en temps réel en projette : pas dans les niveaux cuits)
        Pass
        {
            Tags { "LightMode" = "ShadowCaster" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_shadowcaster
            #include "UnityCG.cginc"
            struct v2f { V2F_SHADOW_CASTER; };
            v2f vert(appdata_base v)
            {
                v2f o;
                TRANSFER_SHADOW_CASTER_NORMALOFFSET(o)
                return o;
            }
            float4 frag(v2f i) : SV_Target { SHADOW_CASTER_FRAGMENT(i) }
            ENDCG
        }

        // ce que voit le calcul des lightmaps : couleur moyenne de la matière et émission (les lampes éclairent la pièce)
        Pass
        {
            Name "META"
            Tags { "LightMode" = "Meta" }
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma require 2darray
            #include "UnityCG.cginc"
            #include "UnityMetaPass.cginc"
            #include "Matieres.cginc"

            Texture2DArray _Couleurs;
            SamplerState sampler_Couleurs;
            half _Emission;

            struct appdata
            {
                float4 vertex : POSITION;
                float4 color : COLOR;
                float2 uv1 : TEXCOORD1;
                float2 uv2 : TEXCOORD2;
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                half4 couleur : TEXCOORD0;
                half4 sale : TEXCOORD1;
                float tranche : TEXCOORD2;
            };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityMetaVertexPosition(v.vertex, v.uv1, v.uv1, unity_LightmapST, unity_DynamicLightmapST);
                int code = (int)(v.uv2.x + 0.5);
                int m = min(code >= 32 ? code - 32 : code, PLOUF_NB_MATIERES - 1);
                o.couleur = half4(GammaToLinearSpace(v.color.rgb), v.color.a);
                o.sale = half4(GammaToLinearSpace(PLOUF_M1[m].rgb), 0);
                o.tranche = m;
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                half4 c = _Couleurs.SampleLevel(sampler_Couleurs, float3(0.5, 0.5, floor(i.tranche + 0.5)), 9);
                half3 albedo = lerp(i.couleur.rgb * c.rgb * 2, i.sale.rgb, c.a);
                UnityMetaInput o;
                UNITY_INITIALIZE_OUTPUT(UnityMetaInput, o);
                o.Albedo = albedo;
                o.Emission = albedo * (i.couleur.a * _Emission);
                return UnityMetaFragment(o);
            }
            ENDCG
        }
    }
    // Version légère pour la borne (Shader.maximumLOD = 150, réglé par Qualite) : une seule lecture de la matière (l'axe
    // qui regarde le plus la face pour la projection), pas de relief, lightmap sans direction, une seule couche de
    // caustiques, pas de reflets de la sonde ni d'éclats. 3 lectures de texture par pixel au lieu de 7 à 11.
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" }
        LOD 150

        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma require 2darray
            #pragma multi_compile _ LIGHTMAP_ON
            #pragma multi_compile_fog
            #pragma shader_feature_local _ FONDU_PROCHE
            #include "PloufCommun.cginc"
            #include "UnityLightingCommon.cginc"
            #include "Matieres.cginc"

            Texture2DArray _Couleurs;
            SamplerState sampler_Couleurs;
            sampler2D _Caustiques;
            half _Emission, _ForceCaustiques, _Proche;
            float4 _TrouA0, _TrouB0, _TrouA1, _TrouB1;
            float _TrouRayon;
            float DansTrou(float3 p, float3 a, float3 b)
            {
                float3 ab = b - a;
                float t = dot(p - a, ab) / max(dot(ab, ab), 1e-4);
                return (t >= 0 && t <= 1 && distance(p, a + ab * t) < _TrouRayon) ? 1 : 0;
            }
            half4 _PloufAbsorptionBas, _PloufAbsorptionHaut;
            float _PloufSeparationEau;

            struct appdata
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 color : COLOR;
                float2 uv0 : TEXCOORD0;
                float2 uv1 : TEXCOORD1;
                float2 uv2 : TEXCOORD2;
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 uv : TEXCOORD0;       // xy : coordonnées de la matière, z : tranche, w : 1 / échelle (projection) ou 0
                float2 uvLum : TEXCOORD1;    // lightmap
                half3 normale : TEXCOORD6;
                float4 monde : TEXCOORD2;    // xyz : position, w : profondeur sous l'eau
                half4 couleur : TEXCOORD3;   // rgb : couleur (linéaire), a : émission
                half4 sale : TEXCOORD4;      // rgb : salissure, a : force des caustiques (selon la pente)
                UNITY_FOG_COORDS(5)
            };

            v2f vert(appdata v)
            {
                v2f o;
                float4 monde = mul(unity_ObjectToWorld, v.vertex);
                o.pos = mul(UNITY_MATRIX_VP, monde);
                int code = (int)(v.uv2.x + 0.5);
                bool avecUV = code >= 32;
                int m = min(avecUV ? code - 32 : code, PLOUF_NB_MATIERES - 1);
                float4 m0 = PLOUF_M0[m];
                float3 N = UnityObjectToWorldNormal(v.normal);
                o.normale = N;
                o.uv = float4(avecUV ? v.uv0 / m0.yz : float2(0, 0), m, avecUV ? 0.0 : 1.0 / m0.y);
                o.uvLum = v.uv1 * unity_LightmapST.xy + unity_LightmapST.zw;
                o.monde = float4(monde.xyz, v.uv2.y);
                o.couleur = half4(GammaToLinearSpace(v.color.rgb), v.color.a);
                o.sale = half4(GammaToLinearSpace(PLOUF_M1[m].rgb), saturate(N.y * 0.7 + 0.3));
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                // faces sans coordonnées : projection sur le seul axe qui regarde le plus la face (choisi au pixel)
                float2 uv = i.uv.xy;
                if (i.uv.w > 0)
                {
                    float3 n = abs(i.normale);
                    float3 p = i.monde.xyz * i.uv.w;
                    uv = (n.x > n.y && n.x > n.z) ? p.yz : (n.y > n.z) ? p.zx : p.xy;
                }
                half4 c = _Couleurs.Sample(sampler_Couleurs, float3(uv, floor(i.uv.z + 0.5)));
                half3 albedo = lerp(i.couleur.rgb * c.rgb * 2, i.sale.rgb, c.a);

                half3 lum;
                #ifdef LIGHTMAP_ON
                    lum = DecodeLightmap(UNITY_SAMPLE_TEX2D(unity_Lightmap, i.uvLum));
                #else
                    lum = ShadeSH9(half4(0, 1, 0, 1)) + _LightColor0.rgb * 0.6;
                #endif
                lum = PloufAssagir(lum);

                half prof = abs(i.monde.w);
                if (i.monde.w > 0.02)
                {
                    half3 absorption = i.monde.y < _PloufSeparationEau ? _PloufAbsorptionBas.rgb : _PloufAbsorptionHaut.rgb;
                    lum *= exp2(-absorption * i.monde.w);
                }
                if (prof > 0.02)
                {
                    float t = _Time.y;
                    half k = tex2D(_Caustiques, i.monde.xz * 0.085 + float2(t * 0.031, t * 0.019)).r;
                    half force = saturate(prof * 0.7) * exp2(-prof * 0.05) * i.sale.a * _ForceCaustiques;
                    lum *= 1 + force * (k * 2.4 - 0.5);
                }

                half3 col = albedo * lum + albedo * (i.couleur.a * _Emission);

                #ifdef FONDU_PROCHE
                    float loin = dot(i.monde.xyz - _WorldSpaceCameraPos, -UNITY_MATRIX_V[2].xyz);   // comme la version complète
                    clip(saturate((loin - _Proche * 0.5) / (_Proche * 0.5)) - PloufTrame(i.pos.xy));
                #endif
                if (_TrouRayon > 0)
                    clip(0.5 - DansTrou(i.monde.xyz, _TrouA0.xyz, _TrouB0.xyz) - DansTrou(i.monde.xyz, _TrouA1.xyz, _TrouB1.xyz));
                UNITY_APPLY_FOG(i.fogCoord, col);
                return half4(col, 1);
            }
            ENDCG
        }
    }
    FallBack Off
}
