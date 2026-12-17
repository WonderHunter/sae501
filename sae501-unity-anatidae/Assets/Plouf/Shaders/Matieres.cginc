// Généré par crea/outils/textures.py : ne pas modifier à la main.
// Une ligne par matière (même ordre que les cases des textures Matieres_*).
// M0 : mode (0 projection 3 axes, 1 coordonnées), échelle u, échelle v (m par répétition), teinte
// M1 : salissure (couleur sRGB), lissé (x)
// M2 : relief, métal, reflet, (libre)
#define PLOUF_NB_MATIERES 21
static const float4 PLOUF_M0[21] = {
    float4(0.0000, 8.0000, 8.0000, 1.0000),   // defaut
    float4(1.0000, 1.0000, 1.0000, 1.0000),   // carrelage
    float4(0.0000, 24.0000, 24.0000, 1.0000),   // porcelaine
    float4(1.0000, 6.0000, 6.0000, 1.0000),   // cuivre
    float4(1.0000, 8.0000, 8.0000, 1.0000),   // pvc
    float4(1.0000, 6.0000, 6.0000, 1.0000),   // fonte
    float4(1.0000, 8.0000, 4.0000, 1.0000),   // brique
    float4(0.0000, 9.0000, 9.0000, 1.0000),   // pierre
    float4(0.0000, 7.0000, 7.0000, 1.0000),   // vase
    float4(0.0000, 3.0000, 3.0000, 1.0000),   // metal
    float4(0.0000, 4.0000, 4.0000, 1.0000),   // plastique
    float4(0.0000, 3.5000, 3.5000, 1.0000),   // mousse
    float4(0.0000, 3.0000, 3.0000, 1.0000),   // bois
    float4(0.0000, 2.5000, 2.5000, 1.0000),   // tissu
    float4(0.0000, 2.0000, 2.0000, 1.0000),   // papier
    float4(0.0000, 2.0000, 2.0000, 1.0000),   // lampe
    float4(0.0000, 7.0000, 7.0000, 1.0000),   // sable
    float4(0.0000, 6.0000, 6.0000, 1.0000),   // roche
    float4(0.0000, 6.0000, 6.0000, 1.0000),   // beton
    float4(0.0000, 1.6000, 1.6000, 1.0000),   // corail
    float4(1.0000, 2.0000, 2.0000, 1.0000),   // tapis
};
static const float4 PLOUF_M1[21] = {
    float4(0.5020, 0.5020, 0.5020, 1.0000),   // defaut
    float4(0.7216, 0.7059, 0.6745, 1.0000),   // carrelage
    float4(0.7882, 0.8078, 0.8392, 1.0000),   // porcelaine
    float4(0.4353, 0.6588, 0.5922, 1.0000),   // cuivre
    float4(0.4314, 0.5294, 0.6588, 1.0000),   // pvc
    float4(0.4784, 0.2471, 0.1333, 1.0000),   // fonte
    float4(0.3176, 0.2902, 0.3451, 1.0000),   // brique
    float4(0.2392, 0.2275, 0.2902, 1.0000),   // pierre
    float4(0.1098, 0.2314, 0.1725, 1.0000),   // vase
    float4(0.2902, 0.2902, 0.3333, 1.0000),   // metal
    float4(0.5020, 0.5020, 0.5020, 1.0000),   // plastique
    float4(0.7216, 0.8745, 0.9490, 1.0000),   // mousse
    float4(0.3608, 0.2275, 0.1176, 1.0000),   // bois
    float4(0.7529, 0.4157, 0.5647, 1.0000),   // tissu
    float4(0.8471, 0.8235, 0.7686, 1.0000),   // papier
    float4(0.5020, 0.5020, 0.5020, 1.0000),   // lampe
    float4(0.6588, 0.5882, 0.4314, 1.0000),   // sable
    float4(0.1804, 0.1725, 0.2000, 1.0000),   // roche
    float4(0.2353, 0.2510, 0.2824, 1.0000),   // beton
    float4(0.4314, 0.2275, 0.3059, 1.0000),   // corail
    float4(0.1098, 0.1255, 0.1569, 1.0000),   // tapis
};
static const float4 PLOUF_M2[21] = {
    float4(0.6000, 0.0000, 0.5000, 0.0000),   // defaut
    float4(1.0000, 0.0000, 1.0000, 0.0000),   // carrelage
    float4(0.5000, 0.0000, 1.0000, 0.0000),   // porcelaine
    float4(1.0000, 0.8500, 0.9000, 0.0000),   // cuivre
    float4(0.6000, 0.0000, 0.7000, 0.0000),   // pvc
    float4(1.0000, 0.4000, 0.4500, 0.0000),   // fonte
    float4(1.0000, 0.0000, 0.3500, 0.0000),   // brique
    float4(1.0000, 0.0000, 0.4000, 0.0000),   // pierre
    float4(1.0000, 0.0000, 0.8000, 0.0000),   // vase
    float4(0.8000, 0.6500, 0.9000, 0.0000),   // metal
    float4(0.5000, 0.0000, 0.8000, 0.0000),   // plastique
    float4(1.0000, 0.0000, 0.3000, 0.0000),   // mousse
    float4(0.8000, 0.0000, 0.3000, 0.0000),   // bois
    float4(1.0000, 0.0000, 0.0500, 0.0000),   // tissu
    float4(1.0000, 0.0000, 0.1000, 0.0000),   // papier
    float4(0.4000, 0.0000, 0.6000, 0.0000),   // lampe
    float4(1.0000, 0.0000, 0.2500, 0.0000),   // sable
    float4(1.0000, 0.0000, 0.3500, 0.0000),   // roche
    float4(0.8000, 0.0000, 0.3000, 0.0000),   // beton
    float4(1.0000, 0.0000, 0.4000, 0.0000),   // corail
    float4(0.9000, 0.5500, 0.8000, 0.0000),   // tapis
};
#define PLOUF_MAT_DEFAUT 0
#define PLOUF_MAT_CARRELAGE 1
#define PLOUF_MAT_PORCELAINE 2
#define PLOUF_MAT_CUIVRE 3
#define PLOUF_MAT_PVC 4
#define PLOUF_MAT_FONTE 5
#define PLOUF_MAT_BRIQUE 6
#define PLOUF_MAT_PIERRE 7
#define PLOUF_MAT_VASE 8
#define PLOUF_MAT_METAL 9
#define PLOUF_MAT_PLASTIQUE 10
#define PLOUF_MAT_MOUSSE 11
#define PLOUF_MAT_BOIS 12
#define PLOUF_MAT_TISSU 13
#define PLOUF_MAT_PAPIER 14
#define PLOUF_MAT_LAMPE 15
#define PLOUF_MAT_SABLE 16
#define PLOUF_MAT_ROCHE 17
#define PLOUF_MAT_BETON 18
#define PLOUF_MAT_CORAIL 19
#define PLOUF_MAT_TAPIS 20
