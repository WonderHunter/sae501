// Eau des niveaux éclairés (Tout à l'égout...) : vaguelettes qui glissent (deux couches de normales), reflets de la pièce
// (sonde cuite, projetée sur sa boîte : on voit la fenêtre, les lampes, les carreaux se refléter), transparence selon
// l'angle (on voit le fond en regardant à ses pieds, un miroir au loin), lumière du lieu (sondes de lumière).
// Couleur et opacité de l'eau dans les sommets (export Blender). Vue d'en dessous : surface claire qui ondule.
// Mélange prémultiplié : les reflets s'ajoutent sans être assombris par la transparence.
Shader "Plouf/EauVive"
{
    Properties
    {
        [NoScaleOffset] _Vagues ("Vagues (normales)", 2D) = "gray" {}
        _Echelle ("Taille des vagues (m)", Float) = 16
        _Vitesse ("Vitesse des vagues", Float) = 1
        _Force ("Force des vagues", Range(0, 2)) = 0.3
        _Reflet ("Reflets", Range(0, 2)) = 1
        _Lisse ("Netteté des reflets", Range(0, 1)) = 0.93
        _MaxReflet ("Reflet maximal (vue rasante)", Range(0, 1)) = 0.75
        _TeinteReflet ("Reflets teintés par l'eau", Range(0, 1)) = 0.35
        _Lumiere ("Lumière dans l'eau", Range(0, 3)) = 1
        _Dessous ("Couleur vue d'en dessous", Color) = (0.55, 0.9, 0.95, 0.6)
    }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        ZWrite Off
        Blend One OneMinusSrcAlpha
        Cull Off

        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_fog
            #include "PloufCommun.cginc"

            sampler2D _Vagues;
            half _Echelle, _Vitesse, _Force, _Reflet, _Lisse, _Lumiere, _MaxReflet, _TeinteReflet;
            half4 _Dessous;

            struct v2f
            {
                float4 pos : SV_POSITION;
                half4 couleur : COLOR;
                float3 monde : TEXCOORD0;
                UNITY_FOG_COORDS(1)
            };

            v2f vert(appdata_full v)
            {
                v2f o;
                float4 monde = mul(unity_ObjectToWorld, v.vertex);
                o.pos = mul(UNITY_MATRIX_VP, monde);
                o.monde = monde.xyz;
                o.couleur = half4(GammaToLinearSpace(v.color.rgb), v.color.a);
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i, half face : VFACE) : SV_Target
            {
                float2 p = i.monde.xz / _Echelle;
                float t = _Time.y * _Vitesse;
                half2 a = tex2D(_Vagues, p + float2(t * 0.021, t * 0.013)).rg * 2 - 1;
                half2 b = tex2D(_Vagues, p * 1.7 + float2(-t * 0.031, t * 0.024)).rg * 2 - 1;
                float3 versCamera = _WorldSpaceCameraPos - i.monde;
                float dist = length(versCamera);
                float3 V = versCamera / dist;
                // les vagues se calment au loin et en vue rasante : sinon chaque pixel renvoie un bout différent de la pièce
                // (voûte sombre, briques, lampes) et l'eau grésille comme de l'herbe
                half proche = saturate(1 - dist / 70);
                half rasant = saturate(abs(V.y) * 2.5);
                half2 pente = (a + b * 0.6) * _Force * (0.3 + 0.7 * rasant) * (0.35 + 0.65 * proche);
                float3 N = normalize(float3(pente.x, 1, pente.y));
                half4 col;
                if (face < 0)
                {
                    // sous l'eau, on regarde la surface : claire, qui ondule, plus brillante quand on regarde droit vers le haut
                    N = -N;
                    half nv = saturate(dot(N, V));
                    half3 haut = _Dessous.rgb * _Lumiere;
                    half eclat = pow(nv, 4) * (0.6 + 0.4 * saturate(pente.x * 3 + 0.5));
                    col.rgb = haut * (0.55 + eclat);
                    col.a = saturate(_Dessous.a + eclat * 0.3);
                    col.rgb *= col.a;
                }
                else
                {
                    half nv = saturate(dot(N, V));
                    half fresnel = (0.02 + 0.98 * pow(1 - nv, 5)) * _MaxReflet;
                    // reflet toujours vers le haut (une vague penchée vers la caméra ne reflète pas le fond), plus flou au loin
                    float3 R = reflect(-V, N);
                    R.y = abs(R.y);
                    half3 reflet = PloufReflet(i.monde, R, (1 - _Lisse) + (1 - proche) * 0.12) * _Reflet;
                    reflet *= lerp(half3(1, 1, 1), i.couleur.rgb * 2.5, _TeinteReflet);
                    // le corps de l'eau : sa couleur (la lumière du lieu vient des reflets)
                    half3 corps = i.couleur.rgb * _Lumiere;
                    half opacite = i.couleur.a;
                    col.rgb = corps * opacite * (1 - fresnel) + reflet * fresnel;
                    col.a = opacite * (1 - fresnel) + fresnel;
                }
                // brume : le mélange est prémultiplié, la couleur de la brume aussi
                half3 brume = unity_FogColor.rgb * col.a;
                UNITY_APPLY_FOG_COLOR(i.fogCoord, col.rgb, brume);
                return col;
            }
            ENDCG
        }
    }
    FallBack Off
}
