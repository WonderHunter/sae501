// Vitres et tunnels de verre (L'aquarium englouti) : teinte et opacité cuites dans les sommets (export Blender).
// Presque invisible de face, plus clair et plus opaque vu par la tranche (on voit où sont les parois).
Shader "Plouf/Verre"
{
    Properties
    {
        _Bord ("Couleur vue par la tranche", Color) = (0.88, 0.98, 1, 0.6)
        _Finesse ("Finesse du reflet", Range(0.5, 8)) = 2.5
    }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        ZWrite Off
        Blend SrcAlpha OneMinusSrcAlpha
        Cull Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "UnityCG.cginc"

            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 couleur : COLOR;
                float3 normale : TEXCOORD0;
                float3 monde : TEXCOORD1;
                UNITY_FOG_COORDS(2)
            };

            half4 _Bord;
            half _Finesse;

            v2f vert(appdata_full v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.couleur = v.color;
                o.normale = UnityObjectToWorldNormal(v.normal);
                o.monde = mul(unity_ObjectToWorld, v.vertex).xyz;
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                float3 vue = normalize(_WorldSpaceCameraPos - i.monde);
                float tranche = pow(1 - saturate(abs(dot(normalize(i.normale), vue))), _Finesse);
                half4 c;
                c.rgb = lerp(i.couleur.rgb, _Bord.rgb, tranche);
                c.a = saturate(lerp(i.couleur.a, _Bord.a, tranche));
                #ifndef UNITY_COLORSPACE_GAMMA
                c.rgb = GammaToLinearSpace(c.rgb);
                #endif
                UNITY_APPLY_FOG(i.fogCoord, c);
                return c;
            }
            ENDCG
        }
    }
}
