// Gerbe d'eau qui sort d'un tuyau plein : surface d'eau lisse et transparente à la bouche, traînées d'écume fines qui
// défilent dans le sens du courant et couvrent tout en tombant (l'eau se charge d'air), reflets de la
// pièce sur les bords (sonde cuite), lumière du lieu (sondes de lumière). Vue de l'intérieur (on sort du tuyau dedans) :
// surface claire qui ondule, comme l'eau vue d'en dessous.
// Sommets (ConstructeurEclairage.Gerbes) : uv0 = (m dans le sens du courant, m en travers), uv1 = (air, fondu),
// couleur = teinte de l'eau (rgb) et opacité (a). Tangente = sens du courant. Mélange prémultiplié.
Shader "Plouf/Jet"
{
    Properties
    {
        [NoScaleOffset] _Ecume ("Écume (R traînées, G bouillon, B relief)", 2D) = "black" {}
        [NoScaleOffset] _Vagues ("Vagues (normales)", 2D) = "gray" {}
        _Echelle ("Taille de l'écume (m)", Float) = 7
        _Couverture ("Écume : à la bouche, en bas", Vector) = (0.08, 0.95, 0, 0)
        _Vitesse ("Vitesse du courant (m/s)", Float) = 9
        _Relief ("Relief de la surface", Range(0, 1)) = 0.25
        _Ondule ("Ondulations (m)", Range(0, 1)) = 0.3
        _Blanc ("Couleur de l'écume", Color) = (0.95, 0.98, 1, 1)
        _Lumiere ("Lumière", Range(0, 3)) = 1.15
        _Reflet ("Reflets", Range(0, 2)) = 1
        _Lisse ("Netteté des reflets", Range(0, 1)) = 0.75
        _Dessous ("Couleur vue de l'intérieur", Color) = (0.6, 0.92, 0.95, 0.5)
    }
    SubShader
    {
        Tags { "Queue" = "Transparent+10" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        ZWrite Off
        Blend One OneMinusSrcAlpha
        Cull Off

        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_fog
            #include "PloufCommun.cginc"

            sampler2D _Ecume, _Vagues;
            half _Echelle, _Vitesse, _Relief, _Ondule, _Lumiere, _Reflet, _Lisse;
            half4 _Blanc, _Dessous, _Couverture;

            struct appdata
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 tangent : TANGENT;
                float2 uv : TEXCOORD0;
                float2 donnees : TEXCOORD1;
                half4 color : COLOR;
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                half4 couleur : COLOR;
                float2 uv : TEXCOORD0;
                half2 donnees : TEXCOORD1;
                float3 monde : TEXCOORD2;
                half3 normale : TEXCOORD3;
                half3 courant : TEXCOORD4;
                half3 lieu : TEXCOORD5;
                UNITY_FOG_COORDS(6)
            };

            v2f vert(appdata v)
            {
                v2f o;
                // la surface ondule : des bosses qui descendent avec le courant, plus fortes quand l'eau est chargée d'air
                float ond = sin(v.uv.x * 0.9 - _Time.y * _Vitesse * 0.9) * 0.55 + sin(v.uv.y * 1.3 + v.uv.x * 0.4 - _Time.y * 3.1) * 0.45;
                v.vertex.xyz += v.normal * (ond * _Ondule * (0.35 + v.donnees.x));
                float4 monde = mul(unity_ObjectToWorld, v.vertex);
                o.pos = mul(UNITY_MATRIX_VP, monde);
                o.monde = monde.xyz;
                o.normale = UnityObjectToWorldNormal(v.normal);
                o.courant = UnityObjectToWorldDir(v.tangent.xyz);
                o.uv = v.uv / _Echelle;
                o.donnees = v.donnees;
                o.couleur = half4(GammaToLinearSpace(v.color.rgb), v.color.a);
                // lumière du lieu, une fois par sommet (moyenne haut / bas : la gerbe est éclairée de partout)
                o.lieu = PloufAssagir(max((ShadeSH9(half4(0, 1, 0, 1)) + ShadeSH9(half4(o.normale, 1))) * 0.5, 0));
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            half4 frag(v2f i, half face : VFACE) : SV_Target
            {
                float t = _Time.y * _Vitesse / _Echelle;
                // deux couches de traînées qui défilent à des vitesses un peu différentes : l'eau ne glisse pas d'un bloc
                // traînées longues et fines (étirées dans le sens du courant), deux couches qui ne glissent pas d'un bloc
                half a = tex2D(_Ecume, float2(i.uv.x * 0.16 - t * 0.16, i.uv.y * 1.3)).r;
                half b = tex2D(_Ecume, float2(i.uv.x * 0.11 - t * 0.12 + 0.37, i.uv.y * 0.9 + 0.19)).r;
                half bo = tex2D(_Ecume, float2(i.uv.x * 1.2 - t * 1.2, i.uv.y * 1.2)).g;
                half air = i.donnees.x;
                // plus l'eau a d'air, plus l'écume couvre : quelques traînées à la bouche, presque tout blanc en bas
                // (le bouillon, en grappes, n'apparaît qu'en arrivant sur l'eau)
                half couverture = lerp(_Couverture.x, _Couverture.y, air);
                half air2 = air * air;
                half motif = (a * 0.55 + b * 0.45) * lerp(1, 0.6, air2) + bo * lerp(0, 0.4, air2);
                half ecume = smoothstep(1 - couverture, 1.15 - couverture, motif);

                // relief : les normales des vagues, étirées dans le sens du courant et qui défilent avec lui
                half2 p = tex2D(_Vagues, float2(i.uv.x * 0.5 - t * 0.5, i.uv.y)).rg * 2 - 1;
                half3 n = normalize(i.normale);
                half3 c = normalize(i.courant - n * dot(i.courant, n));
                half3 tr = cross(n, c);
                half3 N = normalize(n + (c * p.x * 1.6 + tr * p.y) * _Relief);

                float3 versCamera = _WorldSpaceCameraPos - i.monde;
                float3 V = normalize(versCamera);
                half4 col;
                // l'écume diffuse la lumière du lieu, en moins coloré (sinon le vert du canal la rend fluo)
                half3 lieuGris = lerp(dot(i.lieu, half3(0.3, 0.55, 0.15)).xxx, i.lieu, 0.45);
                half3 blanc = _Blanc.rgb * lieuGris * _Lumiere * 1.1;
                if (face < 0)
                {
                    // de l'intérieur : la surface vue d'en dessous, claire, et l'écume qui passe
                    N = -N;
                    half nv = saturate(dot(N, V));
                    half3 haut = _Dessous.rgb * (i.lieu + 0.15) * _Lumiere;
                    col.rgb = lerp(haut * (0.6 + 0.6 * pow(nv, 3)), blanc, ecume * 0.8);
                    col.a = lerp(_Dessous.a, 0.9, ecume);
                    col.rgb *= col.a;
                }
                else
                {
                    half nv = saturate(dot(N, V));
                    half fresnel = 0.03 + 0.97 * pow(1 - nv, 5);
                    // reflet un peu flou et plafonné : les lampes orange du canal y faisaient des taches de rouille
                    half3 reflet = min(PloufReflet(i.monde, reflect(-V, N), 1 - _Lisse) * _Reflet, 1.2);
                    half3 corps = i.couleur.rgb * i.lieu * _Lumiere;
                    half opacite = i.couleur.a;
                    half3 eau = corps * opacite * (1 - fresnel) + reflet * fresnel;
                    half aEau = opacite * (1 - fresnel) + fresnel;
                    // l'écume : blanche, mate, opaque ; un peu de relief (B) pour qu'elle bouillonne
                    half grain = tex2D(_Ecume, float2(i.uv.x * 2.3 - t * 1.1, i.uv.y * 2.3)).b;
                    col.rgb = lerp(eau, blanc * (0.8 + 0.4 * grain), ecume);
                    col.a = lerp(aEau, 0.97, ecume);
                }
                // fondu : sous la surface de l'eau où elle plonge, et aux bords
                half fondu = i.donnees.y;
                // la caméra traverse la gerbe (on y plonge, on en sort porté par l'eau) : elle s'efface devant l'objectif,
                // sinon nappe et traînées couvrent tout l'écran. De l'intérieur, plus tôt : on voit à travers jusqu'au jet
                float prof = dot(i.monde - _WorldSpaceCameraPos, -UNITY_MATRIX_V[2].xyz);
                fondu *= face < 0 ? saturate((prof - 4) / 8) : saturate((prof - 1.5) / 3);
                col *= fondu;
                half3 brume = unity_FogColor.rgb * col.a;
                UNITY_APPLY_FOG_COLOR(i.fogCoord, col.rgb, brume);
                return col;
            }
            ENDCG
        }
    }
    FallBack Off
}
