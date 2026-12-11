// Coureurs des niveaux à l'éclairage cuit (Tout à l'égout...) : pas de lumière en temps réel, tout vient des sondes de
// lumière posées le long de la piste. On en tire :
//   - la lumière d'ambiance du lieu (harmoniques sphériques, comme Unity) ;
//   - une lumière « principale » : la direction d'où vient le plus de lumière dans la sonde (fenêtre, lampes du canal),
//     avec un terminateur doux façon dessin animé et un reflet brillant de plastique ;
//   - un liseré de contour, de la couleur de ce qu'il y a derrière le coureur (et un minimum : il reste lisible
//     dans les tuyaux sombres) ;
//   - les reflets de la sonde de reflets (la salle de bain se reflète sur les coques).
// Couleurs dans les sommets ; alpha = émission (phares, néons). Une seule passe, ni ombre ni lumière en plus.
// _Fondu (réglé par la caméra, par coureur) : le coureur s'efface en pointillés quand il passe devant la caméra.
Shader "Plouf/Coureur"
{
    Properties
    {
        _Brillance ("Brillance", Range(0, 1)) = 0.6
        _Emission ("Force de l'émission", Range(0, 6)) = 2.5
        _Principale ("Force de la lumière principale", Range(0, 3)) = 1.3
        _Contraste ("Contraste ombre / lumière", Range(0, 1)) = 0.55
        _Contour ("Liseré de contour", Range(0, 2)) = 0.8
        _ContourMin ("Liseré minimal", Color) = (0.16, 0.2, 0.26, 1)
        _Reflets ("Reflets de la pièce", Range(0, 2)) = 0.8
        _Fondu ("Visibilité (pointillés)", Range(0, 1)) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" }
        LOD 200

        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_fog
            #include "PloufCommun.cginc"

            half _Brillance, _Emission, _Principale, _Contraste, _Contour, _Reflets, _Fondu;
            half4 _ContourMin;

            struct v2f
            {
                float4 pos : SV_POSITION;
                half4 couleur : COLOR;
                float3 monde : TEXCOORD0;
                half3 normale : TEXCOORD1;
                UNITY_FOG_COORDS(2)
            };

            v2f vert(appdata_full v)
            {
                v2f o;
                float4 monde = mul(unity_ObjectToWorld, v.vertex);
                o.pos = mul(UNITY_MATRIX_VP, monde);
                o.monde = monde.xyz;
                o.normale = UnityObjectToWorldNormal(v.normal);
                o.couleur = half4(GammaToLinearSpace(v.color.rgb), v.color.a);
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                // fondu en pointillés (_Fondu < 1 : un coureur entre la caméra et le joueur, ou tout près d'elle) : on garde
                // une part des pixels, selon la trame fine de PloufCommun, et le reste ne se dessine pas
                if (_Fondu < 0.999)
                    clip(_Fondu - PloufTrame(i.pos.xy));
                half3 n = normalize(i.normale);
                float3 V = normalize(_WorldSpaceCameraPos - i.monde);
                half nv = saturate(dot(n, V));

                // lumière principale lue dans la sonde : direction du gradient (ordre 1), couleur = son amplitude
                half3 gradient = unity_SHAr.xyz * 0.299 + unity_SHAg.xyz * 0.587 + unity_SHAb.xyz * 0.114;
                half3 L = gradient / max(length(gradient), 1e-4);
                half3 cle = PloufGris(max(half3(dot(unity_SHAr.xyz, L), dot(unity_SHAg.xyz, L), dot(unity_SHAb.xyz, L)), 0));
                half3 ambiance = PloufAssagir(max(ShadeSH9(half4(n, 1)), 0));

                // terminateur doux : la forme se lit (côté éclairé / côté ombre) même sous une lumière plate
                half ndl = dot(n, L);
                half bande = smoothstep(-0.15, 0.45, ndl);
                half3 diffus = ambiance * (1 - _Contraste * 0.5) + cle * _Principale * (bande - 0.5) * _Contraste * 2;
                diffus = max(diffus, ambiance * 0.3);

                // reflet brillant du plastique, sous la lumière principale
                half3 H = normalize(L + V);
                half brille = pow(saturate(dot(n, H)), 12 + 80 * _Brillance) * _Brillance * (bande * 0.8 + 0.2);
                half3 eclat = brille * (cle * 2.2 + ambiance * 0.4);

                // liseré : la lumière de derrière le coureur, vue de la caméra
                half bord = pow(1 - nv, 3);
                half3 derriere = PloufGris(max(ShadeSH9(half4(-V, 1)), 0));
                half3 lisere = bord * (derriere * _Contour + _ContourMin.rgb);

                // reflets de la pièce (sonde cuite), surtout sur les bords
                half rugueux = 0.55 - 0.4 * _Brillance;
                half3 reflet = PloufReflet(i.monde, reflect(-V, n), rugueux)
                             * PloufEnvBRDF(half3(0.04, 0.04, 0.04), rugueux, nv) * _Reflets;

                half3 albedo = i.couleur.rgb;
                half3 col = albedo * diffus + eclat + lisere + reflet + albedo * i.couleur.a * _Emission;
                UNITY_APPLY_FOG(i.fogCoord, col);
                return half4(col, 1);
            }
            ENDCG
        }
    }
    FallBack Off
}
