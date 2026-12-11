// Bouillon d'écume posé sur l'eau, là où une gerbe plonge (ou là où un tuyau avale le canal) : écume en grappes qui
// s'éloigne de la chute (ou court vers la bouche), en suivant le courant de chaque sommet (« flowmap » en deux phases
// décalées, pour qu'elle coule sans jamais s'étirer). Lumière du lieu (sondes). Mélange prémultiplié.
// Sommets (ConstructeurEclairage.Gerbes) : uv0 = courant (m/s, en x et z du monde), couleur = teinte (rgb), force (a).
Shader "Plouf/Remous"
{
    Properties
    {
        [NoScaleOffset] _Ecume ("Écume (G bouillon)", 2D) = "black" {}
        _Echelle ("Taille de l'écume (m)", Float) = 3.5
        _Periode ("Durée d'une phase (s)", Float) = 1.2
        _Lumiere ("Lumière", Range(0, 3)) = 1.1
        _Opacite ("Opacité", Range(0, 1)) = 0.92
    }
    SubShader
    {
        Tags { "Queue" = "Transparent+5" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        ZWrite Off
        Blend One OneMinusSrcAlpha
        Cull Off
        Offset -1, -1

        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "UnityCG.cginc"
            #include "PloufCommun.cginc"

            sampler2D _Ecume;
            half _Echelle, _Periode, _Lumiere, _Opacite;

            struct appdata
            {
                float4 vertex : POSITION;
                float2 flux : TEXCOORD0;
                half4 color : COLOR;
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                half4 couleur : COLOR;
                float2 p : TEXCOORD0;
                float2 flux : TEXCOORD1;
                float prof : TEXCOORD3;
                UNITY_FOG_COORDS(2)
            };

            v2f vert(appdata v)
            {
                v2f o;
                float4 monde = mul(unity_ObjectToWorld, v.vertex);
                o.pos = mul(UNITY_MATRIX_VP, monde);
                o.p = monde.xz / _Echelle;
                o.flux = v.flux * _Periode / _Echelle;
                o.prof = dot(monde.xyz - _WorldSpaceCameraPos, -UNITY_MATRIX_V[2].xyz);
                half3 lieu = PloufAssagir(max(ShadeSH9(half4(0, 1, 0, 1)), 0));
                lieu = lerp(dot(lieu, half3(0.3, 0.55, 0.15)).xxx, lieu, 0.45);
                o.couleur = half4(GammaToLinearSpace(v.color.rgb) * lieu * _Lumiere, v.color.a);
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                float t = _Time.y / _Periode;
                float ph1 = frac(t), ph2 = frac(t + 0.5);
                half g1 = tex2D(_Ecume, i.p - i.flux * ph1).g;
                half g2 = tex2D(_Ecume, i.p * 1.13 - i.flux * ph2 + 0.5).g;
                // chaque couche s'efface quand elle revient en arrière : on ne voit jamais le saut
                half bo = lerp(g1, g2, abs(1 - 2 * ph1));
                half force = i.couleur.a;
                half ecume = smoothstep(1 - force, 1.25 - force * 0.9, bo * 0.8 + force * 0.4);
                // la caméra arrive dessus en sortant d'une gerbe : l'écume s'efface devant l'objectif
                half a = ecume * _Opacite * saturate((i.prof - 1.5) / 3);
                half4 col = half4(i.couleur.rgb * a, a);
                half3 brume = unity_FogColor.rgb * col.a;
                UNITY_APPLY_FOG_COLOR(i.fogCoord, col.rgb, brume);
                return col;
            }
            ENDCG
        }
    }
    FallBack Off
}
