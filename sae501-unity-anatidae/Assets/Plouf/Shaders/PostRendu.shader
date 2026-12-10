// Finition de l'image (script PostRendu sur chaque caméra) :
//   0 : seuil du halo + réduction de moitié      1 : réduction (Kawase)      2 : agrandissement (tente) + palier du dessous
//   3 : image finale : antialiasing (FXAA léger), halo, exposition, tons ACES, saturation, vignette, tramage.
//   4 : luminosité moyenne de l'image (moyenne des logarithmes sur 8 x 8 points), mélangée à celle d'avant :
//       l'exposition s'adapte doucement (on sort des égouts sombres : la salle de bain éblouit un instant).
Shader "Hidden/Plouf/PostRendu"
{
    Properties
    {
        _MainTex ("", 2D) = "black" {}
    }
    CGINCLUDE
    #include "UnityCG.cginc"

    sampler2D _MainTex;
    float4 _MainTex_TexelSize;
    sampler2D _Plus;
    sampler2D _Halo;
    sampler2D _Expo;          // 1 x 1 : luminosité moyenne adaptée
    sampler2D _Precedent;     // 1 x 1 : celle de l'image d'avant
    half _Adaptation, _Cle, _ExpoMin, _ExpoMax, _AutoExpo;
    float4 _Seuil;        // seuil, seuil - genou, 2 genou, 0.25 / genou
    half _ForceHalo, _Exposition, _Saturation, _Contraste, _Vignette, _Antialiasing;
    half3 _Teinte;

    struct v2f
    {
        float4 pos : SV_POSITION;
        float2 uv : TEXCOORD0;
    };

    v2f vert(appdata_img v)
    {
        v2f o;
        o.pos = UnityObjectToClipPos(v.vertex);
        o.uv = v.texcoord;
        return o;
    }

    half3 Lire(float2 uv) { return tex2D(_MainTex, uv).rgb; }

    // exposition (réglage x adaptation de l'œil) : appliquée AVANT le seuil du halo, pour que seul ce qui reste plus
    // blanc que blanc après exposition brille (sinon une pièce ensoleillée devient un grand brouillard lumineux)
    half Expo()
    {
        half auto_ = _AutoExpo > 0.5 ? clamp(_Cle / max(tex2D(_Expo, float2(0.5, 0.5)).r, 1e-3), _ExpoMin, _ExpoMax) : 1;
        return _Exposition * auto_;
    }

    // moyenne pondérée par 1 / (1 + luminosité) : un pixel isolé très brillant ne fait pas clignoter le halo
    half3 Karis(half3 a, half3 b, half3 c, half3 d)
    {
        half4 wa = half4(1, 1, 1, 1) / (1 + half4(Luminance(a), Luminance(b), Luminance(c), Luminance(d)));
        return (a * wa.x + b * wa.y + c * wa.z + d * wa.w) / dot(wa, 1);
    }

    half3 Seuil(half3 c)
    {
        half br = max(c.r, max(c.g, c.b));
        half rq = clamp(br - _Seuil.y, 0, _Seuil.z);
        rq = _Seuil.w * rq * rq;
        return c * (max(rq, br - _Seuil.x) / max(br, 1e-4));
    }

    half4 fragSeuil(v2f i) : SV_Target
    {
        float4 d = _MainTex_TexelSize.xyxy * float4(-1, -1, 1, 1);
        half3 c = Karis(Lire(i.uv + d.xy), Lire(i.uv + d.zy), Lire(i.uv + d.xw), Lire(i.uv + d.zw)) * Expo();
        return half4(Seuil(min(c, 64)), 1);
    }

    half4 fragReduire(v2f i) : SV_Target
    {
        float4 d = _MainTex_TexelSize.xyxy * float4(-1, -1, 1, 1);
        half3 c = Lire(i.uv) * 4 + Lire(i.uv + d.xy) + Lire(i.uv + d.zy) + Lire(i.uv + d.xw) + Lire(i.uv + d.zw);
        return half4(c * 0.125, 1);
    }

    half4 fragAgrandir(v2f i) : SV_Target
    {
        float2 t = _MainTex_TexelSize.xy;
        half3 c = Lire(i.uv + float2(-2, 0) * t) + Lire(i.uv + float2(2, 0) * t) + Lire(i.uv + float2(0, -2) * t) + Lire(i.uv + float2(0, 2) * t)
                + (Lire(i.uv + float2(-1, -1) * t) + Lire(i.uv + float2(1, -1) * t) + Lire(i.uv + float2(-1, 1) * t) + Lire(i.uv + float2(1, 1) * t)) * 2;
        return half4(c / 12 + tex2D(_Plus, i.uv).rgb, 1);
    }

    // --- image finale -----------------------------------------------------------------------------------------

    half Luma(half3 c) { c = c / (1 + c); return dot(c, half3(0.299, 0.587, 0.114)); }

    // FXAA « console » (Lottes) : 5 lectures, 4 de plus seulement sur les bords
    half3 Antialiasing(float2 uv)
    {
        float2 t = _MainTex_TexelSize.xy;
        half3 cM = Lire(uv);
        half lNW = Luma(Lire(uv + float2(-0.5, -0.5) * t));
        half lNE = Luma(Lire(uv + float2(0.5, -0.5) * t));
        half lSW = Luma(Lire(uv + float2(-0.5, 0.5) * t));
        half lSE = Luma(Lire(uv + float2(0.5, 0.5) * t));
        half lM = Luma(cM);
        half lMin = min(lM, min(min(lNW, lNE), min(lSW, lSE)));
        half lMax = max(lM, max(max(lNW, lNE), max(lSW, lSE)));
        UNITY_BRANCH
        if (lMax - lMin < max(0.04, lMax * 0.12)) return cM;
        float2 dir = float2(-((lNW + lNE) - (lSW + lSE)), (lNW + lSW) - (lNE + lSE));
        half reduire = max((lNW + lNE + lSW + lSE) * 0.03125, 1.0 / 128);
        dir = clamp(dir / (min(abs(dir.x), abs(dir.y)) + reduire), -6, 6) * t;
        half3 a = 0.5 * (Lire(uv + dir * (1.0 / 3 - 0.5)) + Lire(uv + dir * (2.0 / 3 - 0.5)));
        half3 b = a * 0.5 + 0.25 * (Lire(uv - dir * 0.5) + Lire(uv + dir * 0.5));
        half lB = Luma(b);
        return (lB < lMin || lB > lMax) ? a : b;
    }

    // tons ACES (approximation de S. Hill) : les lumières très fortes deviennent blanches sans écraser les couleurs
    half3 ACES(half3 c)
    {
        const half3x3 entree = half3x3(0.59719, 0.35458, 0.04823, 0.07600, 0.90834, 0.01566, 0.02840, 0.13383, 0.83777);
        const half3x3 sortie = half3x3(1.60475, -0.53108, -0.07367, -0.10208, 1.10813, -0.00605, -0.00327, -0.07276, 1.07602);
        c = mul(entree, c);
        half3 a = c * (c + 0.0245786) - 0.000090537;
        half3 b = c * (0.983729 * c + 0.4329510) + 0.238081;
        return saturate(mul(sortie, a / b));
    }

    half4 fragMoyenne(v2f i) : SV_Target
    {
        float somme = 0;
        for (int y = 0; y < 8; y++)
            for (int x = 0; x < 8; x++)
            {
                float2 uv = (float2(x, y) + 0.5) / 8.0;
                // le centre de l'image compte plus que les bords
                float poids = 1.25 - length(uv - 0.5);
                somme += log(max(Luminance(Lire(uv)), 1e-3)) * poids;
            }
        float poidsTotal = 0;
        for (int k = 0; k < 64; k++) poidsTotal += 1.25 - length((float2(k % 8, k / 8) + 0.5) / 8.0 - 0.5);
        float lum = exp(somme / poidsTotal);
        float avant = tex2D(_Precedent, float2(0.5, 0.5)).r;
        return lerp(avant, lum, _Adaptation).xxxx;
    }

    half4 fragFinal(v2f i) : SV_Target
    {
        half3 c = _Antialiasing > 0.5 ? Antialiasing(i.uv) : Lire(i.uv);
        c = (c * Expo() + tex2D(_Halo, i.uv).rgb * _ForceHalo) * _Teinte;
        c = ACES(c);
        // saturation et contraste (sur l'image affichée, en sRGB)
        half3 s = LinearToGammaSpace(c);
        half l = dot(s, half3(0.2126, 0.7152, 0.0722));
        s = lerp(l.xxx, s, _Saturation);
        s = saturate((s - 0.5) * _Contraste + 0.5);
        float2 v = i.uv - 0.5;
        s *= 1 - _Vignette * saturate(dot(v, v) * 2.2 - 0.12);
        // tramage : pas de bandes dans les dégradés de la brume
        float n = frac(52.9829189 * frac(dot(i.pos.xy, float2(0.06711056, 0.00583715))));
        s += (n - 0.5) / 255.0;
        return half4(GammaToLinearSpace(saturate(s)), 1);
    }
    ENDCG

    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragSeuil
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragReduire
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragAgrandir
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragFinal
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragMoyenne
            #pragma target 3.0
            ENDCG }
    }
}
