// Couleurs cuites dans les sommets (export Blender) : un seul matériau pour tous les modèles.
// Canal alpha du sommet = force de l'émission (lave, anneaux turbo, phares...).
Shader "Plouf/CouleursSommets"
{
    Properties
    {
        _Brillance ("Brillance", Range(0, 1)) = 0.6
        _Emission ("Force de l'émission", Range(0, 6)) = 2.5
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200

        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows vertex:vert
        #pragma target 3.0

        struct Input
        {
            float4 couleur;
        };

        half _Brillance;
        half _Emission;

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
            o.Albedo = c;
            o.Metallic = 0;
            o.Smoothness = _Brillance;
            o.Emission = c * IN.couleur.a * _Emission;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
