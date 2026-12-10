// Ombre ronde sous un coureur (niveaux à l'éclairage cuit : le soleil n'y projette plus d'ombres en temps réel).
// Un carré posé sur le fond ou sur l'eau, qui assombrit en multipliant ; bord très doux ; force dans la couleur du sommet.
Shader "Plouf/OmbreRonde"
{
    Properties
    {
        _Couleur ("Couleur de l'ombre", Color) = (0.25, 0.3, 0.45, 1)
        _Force ("Force", Range(0, 1)) = 0.6
    }
    SubShader
    {
        Tags { "Queue" = "Transparent+10" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        ZWrite Off
        Blend DstColor Zero
        Offset -2, -2
        Cull Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            half4 _Couleur;
            half _Force;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                half force : TEXCOORD1;
            };

            v2f vert(appdata_full v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord.xy * 2 - 1;
                o.force = v.color.a * _Force;
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                half d = dot(i.uv, i.uv);
                half a = saturate(1 - d);
                a = a * a * (3 - 2 * a) * i.force;
                return half4(lerp(half3(1, 1, 1), _Couleur.rgb, a), 1);
            }
            ENDCG
        }
    }
}
