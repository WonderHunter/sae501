// Rayons de soleil dans l'air (Tout à l'égout : la fenêtre de la salle de bain) : prismes étirés le long du soleil,
// dessinés en additif. u = 0 à la fenêtre, 1 au bout ; v = 0..1 en travers de chaque face.
// Une face vue par la tranche s'efface (on ne voit pas les plans), les bords et le bout sont fondus, et le rayon
// disparaît quand la caméra est dedans (sinon tout l'écran blanchit). Une poussière lumineuse ondule doucement.
// Coût : un calcul très simple par pixel, pas de texture.
Shader "Plouf/Rayons"
{
    Properties
    {
        _Couleur ("Couleur", Color) = (1, 0.84, 0.6, 1)
        _Force ("Force", Range(0, 2)) = 0.07
        _Proche ("Distance où le rayon s'efface (m)", Float) = 10
    }
    SubShader
    {
        Tags { "Queue" = "Transparent+20" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Blend One One
        ZWrite Off
        Cull Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "UnityCG.cginc"

            half4 _Couleur;
            half _Force, _Proche;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 monde : TEXCOORD1;
                half3 normale : TEXCOORD2;
                UNITY_FOG_COORDS(3)
            };

            v2f vert(appdata_base v)
            {
                v2f o;
                float4 monde = mul(unity_ObjectToWorld, v.vertex);
                o.pos = mul(UNITY_MATRIX_VP, monde);
                o.monde = monde.xyz;
                o.uv = v.texcoord.xy;
                o.normale = UnityObjectToWorldNormal(v.normal);
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                float3 versCamera = _WorldSpaceCameraPos - i.monde;
                float d = length(versCamera);
                half face = abs(dot(normalize(i.normale), versCamera / d));
                half tranche = smoothstep(0.05, 0.6, face);
                half travers = sin(i.uv.y * 3.14159);
                travers *= travers;
                half le_long = smoothstep(0.0, 0.12, i.uv.x) * pow(saturate(1 - i.uv.x), 1.6);
                half pres = saturate((d - _Proche) / (_Proche * 2));
                // poussière : de lentes ondulations de lumière dans le rayon
                float t = _Time.y;
                half poussiere = 0.8 + 0.2 * sin(i.uv.x * 23 + t * 0.7 + i.uv.y * 5) * sin(i.uv.x * 9 - t * 0.4);
                half3 col = _Couleur.rgb * (_Force * tranche * travers * le_long * pres * poussiere);
                UNITY_APPLY_FOG_COLOR(i.fogCoord, col, half3(0, 0, 0));
                return half4(col, 0);
            }
            ENDCG
        }
    }
    FallBack Off
}
