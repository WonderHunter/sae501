// Fond vu sous l'eau (ciel de la caméra quand elle plonge) : bleu clair vers la surface, bleu de la brume à l'horizon,
// bleu nuit vers le fond, et des rayons de lumière qui tombent de la surface. Évite l'impression d'être « dans le vide ».
Shader "Plouf/FondMarin"
{
    Properties
    {
        _Haut ("Vers la surface", Color) = (0.55, 0.9, 1.0, 1)
        _Horizon ("Horizon (couleur de la brume)", Color) = (0.12, 0.46, 0.70, 1)
        _Bas ("Vers le fond", Color) = (0.03, 0.12, 0.3, 1)
        _Rayons ("Rayons de lumière", Range(0, 1)) = 0.35
    }
    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" }
        Cull Off
        ZWrite Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            half4 _Haut, _Horizon, _Bas;
            half _Rayons;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 dir : TEXCOORD0;
            };

            v2f vert(appdata_base v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.dir = v.vertex.xyz;
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                float3 d = normalize(i.dir);
                half3 c = d.y > 0 ? lerp(_Horizon.rgb, _Haut.rgb, pow(saturate(d.y), 0.7))
                                  : lerp(_Horizon.rgb, _Bas.rgb, pow(saturate(-d.y), 0.6));
                // rayons de lumière qui descendent de la surface et ondulent doucement
                float angle = atan2(d.x, d.z);
                float rayons = 0.5 + 0.5 * sin(angle * 9 + sin(angle * 4 + _Time.y * 0.4) * 1.5 + _Time.y * 0.25);
                rayons = rayons * rayons * rayons;
                c += rayons * pow(saturate(d.y + 0.15), 1.5) * _Rayons * half3(0.6, 0.9, 1.0);
                half4 sortie = half4(c, 1);
                #ifndef UNITY_COLORSPACE_GAMMA
                sortie.rgb = GammaToLinearSpace(sortie.rgb);
                #endif
                return sortie;
            }
            ENDCG
        }
    }
}
