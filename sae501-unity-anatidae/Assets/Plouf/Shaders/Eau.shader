// Surface du lagon : couleur et opacité cuites dans les sommets selon la profondeur (export Blender).
// Non éclairée (la couleur reste turquoise), reflet du ciel en vue rasante, vue d'en dessous plus claire.
Shader "Plouf/Eau"
{
    Properties
    {
        _Opacite ("Opacité", Range(0, 1)) = 1
        _Ciel ("Couleur du ciel (reflet)", Color) = (0.62, 0.86, 1, 1)
        _Reflet ("Reflet en vue rasante", Range(0, 1)) = 0.45
        _Dessous ("Couleur vue d'en dessous", Color) = (0.62, 0.95, 0.98, 0.55)
        _Vagues ("Vagues", Range(0, 1)) = 0.06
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
                float3 monde : TEXCOORD0;
                UNITY_FOG_COORDS(1)
            };

            half _Opacite;
            half4 _Ciel;
            half _Reflet;
            half4 _Dessous;
            half _Vagues;

            v2f vert(appdata_full v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.couleur = v.color;
                o.monde = mul(unity_ObjectToWorld, v.vertex).xyz;
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i, half face : VFACE) : SV_Target
            {
                half4 c = i.couleur;
                if (face < 0)
                {
                    c = _Dessous;
                }
                else
                {
                    float3 vue = normalize(_WorldSpaceCameraPos - i.monde);
                    float rasant = pow(1 - saturate(abs(vue.y)), 4);
                    // petites vagues qui scintillent
                    float onde = sin(i.monde.x * 0.35 + _Time.y * 1.3) * sin(i.monde.z * 0.31 - _Time.y * 1.1);
                    c.rgb = lerp(c.rgb, _Ciel.rgb, rasant * _Reflet);
                    c.rgb += onde * _Vagues;
                    c.a = saturate(max(c.a, rasant * 0.9)) * _Opacite;
                }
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
