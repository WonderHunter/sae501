// La pieuvre invisible (ulti) : les couleurs des sommets, presque transparentes, avec un liseré cyan sur les bords
// pour qu'on la devine quand même.
Shader "Plouf/Fantome"
{
    Properties
    {
        _Opacite ("Opacité", Range(0, 1)) = 0.15
        _Lisere ("Force du liseré", Range(0, 3)) = 1.4
        _Brillance ("Brillance", Range(0, 1)) = 0.8
    }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        LOD 200

        CGPROGRAM
        #pragma surface surf Standard alpha:fade vertex:vert
        #pragma target 3.0

        struct Input
        {
            float4 couleur;
            float3 viewDir;
        };

        half _Opacite;
        half _Lisere;
        half _Brillance;

        void vert(inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.couleur = v.color;
        }

        void surf(Input IN, inout SurfaceOutputStandard o)
        {
            float3 c = IN.couleur.rgb;
            #ifndef UNITY_COLORSPACE_GAMMA
            c = GammaToLinearSpace(c);
            #endif
            half bord = pow(1.0 - saturate(dot(normalize(IN.viewDir), o.Normal)), 3.0);
            o.Albedo = c;
            o.Metallic = 0;
            o.Smoothness = _Brillance;
            o.Emission = half3(0.55, 0.95, 1.0) * bord * _Lisere;
            o.Alpha = saturate(_Opacite + bord * 0.6);
        }
        ENDCG
    }
    FallBack "Transparent/Diffuse"
}
