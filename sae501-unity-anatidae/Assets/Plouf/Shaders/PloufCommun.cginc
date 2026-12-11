// Outils partagés par les shaders du décor et de l'eau (Plouf/Decor, Plouf/EauVive).
#ifndef PLOUF_COMMUN_INCLUDED
#define PLOUF_COMMUN_INCLUDED

#include "UnityCG.cginc"
#include "UnityStandardUtils.cginc"

// Réponse moyenne d'un reflet selon la rugosité et l'angle (approximation de Karis, sans table) :
// c'est elle qui donne le liseré brillant au bord de la porcelaine et des tuyaux.
half3 PloufEnvBRDF(half3 f0, half rugueux, half nv)
{
    const half4 c0 = half4(-1.0, -0.0275, -0.572, 0.022);
    const half4 c1 = half4(1.0, 0.0425, 1.04, -0.04);
    half4 r = rugueux * c0 + c1;
    half a004 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    half2 ab = half2(-1.04, 1.04) * a004 + r.zw;
    return f0 * ab.x + ab.y;
}

// Reflet de la sonde la plus proche (cuite), projeté sur la boîte de la pièce quand la sonde en a une.
half3 PloufReflet(float3 monde, float3 direction, half rugueux)
{
    float3 r = BoxProjectedCubemapDirection(direction, monde, unity_SpecCube0_ProbePosition, unity_SpecCube0_BoxMin, unity_SpecCube0_BoxMax);
    half mip = rugueux * (1.7 - 0.7 * rugueux) * UNITY_SPECCUBE_LOD_STEPS;
    half4 c = UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0, r, mip);
    return DecodeHDR(c, unity_SpecCube0_HDR);
}

// Lumière assagie (réglée par EclairageNiveau, 0 sans réglage = telle quelle). La lumière cuite rebondit sur des murs
// très colorés (cuivre, tuyau bleu, lampes colorées) et en prenait toute la couleur : on la ramène vers le blanc, sans
// toucher à la couleur des matières, et on relève les coins sombres (ombres moins dures, coureurs lisibles de dos).
half _PloufLumiereAssagie;    // 0 : telle quelle, 1 : blanche
half _PloufLumierePlancher;   // lumière ajoutée dans le noir (s'efface sous une lumière franche)

half3 PloufGris(half3 lum)
{
    return lerp(lum, dot(lum, half3(0.2126, 0.7152, 0.0722)).xxx, _PloufLumiereAssagie);
}

half3 PloufAssagir(half3 lum)
{
    lum = PloufGris(lum);
    return lum + _PloufLumierePlancher / (1 + 4 * dot(lum, half3(0.2126, 0.7152, 0.0722)));
}

// Bruit de tramage (« interleaved gradient noise ») : pour effacer en pointillés ce qui frôle la caméra.
float PloufTrame(float2 pixel)
{
    return frac(52.9829189 * frac(dot(pixel, float2(0.06711056, 0.00583715))));
}

#endif
