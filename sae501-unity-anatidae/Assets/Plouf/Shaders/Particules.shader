// Particules des niveaux éclairés (bulles, écume, gerbes, jet de la cascade) : disque doux calculé (pas de texture),
// éclairé par les sondes de lumière du lieu (une bulle n'est pas blanche fluo dans un tuyau sombre), un peu de lumière
// propre pour rester visible, brume. Couleur et opacité : celles des particules (sommets).
Shader "Plouf/Particules"
{
    Properties
    {
        _Lumiere ("Lumière du lieu", Range(0, 3)) = 1.1
        _Propre ("Lumière propre", Range(0, 1)) = 0.18
        _Coeur ("Cœur plus dense", Range(0, 1)) = 0.35
        _Proche ("Effacée à moins de (m)", Range(0, 5)) = 1.5
    }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "IgnoreProjector" = "True" "PreviewType" = "Plane" }
        Blend SrcAlpha OneMinusSrcAlpha
        ZWrite Off
        Cull Off

        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "UnityCG.cginc"
            #include "PloufCommun.cginc"

            half _Lumiere, _Propre, _Coeur, _Proche;

            struct appdata
            {
                float4 vertex : POSITION;
                half4 color : COLOR;
                float2 uv : TEXCOORD0;
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                half4 couleur : COLOR;
                float2 uv : TEXCOORD0;
                UNITY_FOG_COORDS(1)
            };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv * 2 - 1;
                // lumière du lieu (moyenne du haut et du bas de la sonde), calculée une fois par sommet
                half3 lieu = PloufAssagir(max((ShadeSH9(half4(0, 1, 0, 1)) + ShadeSH9(half4(0, -1, 0, 1))) * 0.5, 0));
                half3 c = GammaToLinearSpace(v.color.rgb);
                // une goutte collée à l'objectif n'est qu'une grosse tache floue : elle s'efface en approchant
                float loin = -UnityObjectToViewPos(v.vertex).z;
                half pres = saturate((loin - _Proche) / (_Proche * 2 + 1e-3));
                o.couleur = half4(c * (lieu * _Lumiere + _Propre), v.color.a * pres);
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                half d = length(i.uv);
                half bord = saturate(1 - d);
                half a = bord * bord * (1 + _Coeur * 2 * bord);
                half4 col = half4(i.couleur.rgb, saturate(a) * i.couleur.a);
                UNITY_APPLY_FOG(i.fogCoord, col.rgb);
                return col;
            }
            ENDCG
        }
    }
    FallBack Off
}
