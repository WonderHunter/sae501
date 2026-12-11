// Couleurs cuites dans les sommets (export Blender) : un seul matériau pour tous les modèles.
// Canal alpha du sommet = force de l'émission (lave, anneaux turbo, phares...).
// Éclairage léger (une seule lumière, diffus adouci + petit reflet brillant façon plastique Fall Guys) :
// la borne n'a pas de carte graphique, le modèle « Standard » de Unity coûtait trop cher.
// Sous l'eau, des caustiques (reflets de lumière qui dansent) sur ce qui regarde vers le haut.
// _Fondu (réglé par la caméra sur les coureurs) : le coureur s'efface en pointillés quand il passe devant la caméra.
Shader "Plouf/CouleursSommets"
{
    Properties
    {
        _Brillance ("Brillance", Range(0, 1)) = 0.6
        _Emission ("Force de l'émission", Range(0, 6)) = 2.5
        _Caustiques ("Caustiques sous l'eau", Range(0, 1)) = 0.55
        _TeinteEau ("Teinte bleue sous l'eau", Range(0, 1)) = 1
        _Fondu ("Visibilité (pointillés)", Range(0, 1)) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200

        CGPROGRAM
        #pragma surface surf Plouf vertex:vert noforwardadd halfasview nolightmap nodynlightmap nodirlightmap nometa
        #pragma target 3.0

        struct Input
        {
            float4 couleur;
            float3 worldPos;
            float3 worldNormal;
            float4 screenPos;
        };

        half _Brillance;
        half _Emission;
        half _Caustiques;
        half _TeinteEau;
        half _Fondu;

        // fondu en pointillés : on garde une part des pixels selon une trame fine (bruit de gradient entrelacé)
        float PloufTrame(float2 px) { return frac(52.9829189 * frac(dot(px, float2(0.06711056, 0.00583715)))); }

        // diffus « enveloppant » (les ombres propres restent douces) + reflet brillant
        half4 LightingPlouf(SurfaceOutput s, half3 lumiere, half3 milieu, half attenuation)
        {
            half diffus = saturate(dot(s.Normal, lumiere) * 0.7 + 0.3);
            half reflet = pow(saturate(dot(s.Normal, milieu)), 10 + 70 * s.Gloss) * s.Specular;
            half4 c;
            c.rgb = (s.Albedo * diffus + reflet) * _LightColor0.rgb * attenuation;
            c.a = s.Alpha;
            return c;
        }

        void vert(inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.couleur = v.color;
        }

        void surf(Input IN, inout SurfaceOutput o)
        {
            if (_Fondu < 0.999)
                clip(_Fondu - PloufTrame(IN.screenPos.xy / max(IN.screenPos.w, 1e-5) * _ScreenParams.xy));
            float3 c = IN.couleur.rgb;
            #ifndef UNITY_COLORSPACE_GAMMA
            c = GammaToLinearSpace(c);
            #endif
            // sous l'eau, tout bleuit avec la profondeur (moins sur les persos, qui doivent rester lisibles)
            float eau = saturate(-IN.worldPos.y * 0.25) * _TeinteEau;
            float profond = saturate(-IN.worldPos.y / 30) * _TeinteEau;
            float3 teinte = lerp(float3(1, 1, 1), float3(0.62, 0.84, 0.98), eau);
            teinte = lerp(teinte, float3(0.45, 0.68, 0.9), profond);
            o.Albedo = c * teinte;
            o.Specular = _Brillance;
            o.Gloss = _Brillance;
            o.Emission = c * IN.couleur.a * _Emission;
            o.Alpha = 1;

            // caustiques : lignes de lumière qui ondulent, sous la surface, plus faibles en profondeur
            float sous = saturate(-IN.worldPos.y * 0.5) * saturate(1 + IN.worldPos.y / 40) * saturate(IN.worldNormal.y);
            if (sous > 0.01)
            {
                float2 p = IN.worldPos.xz * 0.22;
                float t = _Time.y;
                float a = sin(p.x * 2.0 + sin(p.y * 1.7 + t * 0.9) * 1.6 + t);
                float b = sin(p.y * 2.2 + sin(p.x * 1.4 - t * 0.7) * 1.6 - t * 0.8);
                float k = saturate(1 - abs(a + b) * 0.5);
                k *= k;
                k *= k;
                o.Emission += k * sous * _Caustiques * float3(0.7, 0.95, 1.0);
            }
        }
        ENDCG
    }
    FallBack "Diffuse"
}
