using System;
using System.Collections.Generic;
using System.Text;

namespace Plouf
{
    /// <summary>
    /// Générateur de QR code minimal (mode octets, versions 1 à 10, correction L ou M), sans bibliothèque.
    /// Suit la norme ISO/IEC 18004 : données + Reed-Solomon, motifs fixes, choix du meilleur des 8 masques.
    /// Encoder(texte) renvoie la grille des modules [y, x] (true = noir), sans la marge blanche.
    /// Écrit en C# simple pour pouvoir être testé hors d'Unity.
    /// </summary>
    public static class QrCode
    {
        // par version (index 1 à 10) : codewords de correction par bloc, et nombre de blocs
        static readonly int[] EccParBlocL = { -1, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18 };
        static readonly int[] EccParBlocM = { -1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26 };
        static readonly int[] BlocsL = { -1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4 };
        static readonly int[] BlocsM = { -1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5 };

        public static bool[,] Encoder(string texte, bool correctionForte = true)
        {
            byte[] octets = Encoding.UTF8.GetBytes(texte);
            int[] eccParBloc = correctionForte ? EccParBlocM : EccParBlocL;
            int[] blocs = correctionForte ? BlocsM : BlocsL;
            int formatNiveau = correctionForte ? 0 : 1;   // bits de format : M = 00, L = 01

            // plus petite version qui contient les données
            int version = -1;
            for (int v = 1; v <= 10; v++)
            {
                int bitsCompte = v <= 9 ? 8 : 16;
                int capacite = (ModulesDonnees(v) / 8 - eccParBloc[v] * blocs[v]) * 8;
                if (4 + bitsCompte + octets.Length * 8 <= capacite) { version = v; break; }
            }
            if (version < 0) throw new ArgumentException("Texte trop long pour un QR code de version 10");

            // --- flux de bits : mode octets, longueur, données, terminateur, bourrage ---
            var bits = new List<bool>();
            Ajouter(bits, 4, 4);
            Ajouter(bits, octets.Length, version <= 9 ? 8 : 16);
            foreach (byte b in octets) Ajouter(bits, b, 8);
            int nbDonnees = ModulesDonnees(version) / 8 - eccParBloc[version] * blocs[version];
            int capaciteBits = nbDonnees * 8;
            Ajouter(bits, 0, Math.Min(4, capaciteBits - bits.Count));
            Ajouter(bits, 0, (8 - bits.Count % 8) % 8);
            for (int pad = 0xEC; bits.Count < capaciteBits; pad ^= 0xEC ^ 0x11) Ajouter(bits, pad, 8);
            var donnees = new byte[nbDonnees];
            for (int i = 0; i < bits.Count; i++) if (bits[i]) donnees[i >> 3] |= (byte)(1 << (7 - (i & 7)));

            byte[] tout = AjouterCorrection(donnees, version, eccParBloc[version], blocs[version]);

            // --- la grille ---
            int taille = version * 4 + 17;
            var modules = new bool[taille, taille];
            var fixe = new bool[taille, taille];
            DessinerMotifs(modules, fixe, version, taille);
            DessinerFormat(modules, fixe, taille, formatNiveau, 0);
            DessinerDonnees(modules, fixe, taille, tout);

            int meilleurMasque = 0;
            long meilleurePenalite = long.MaxValue;
            for (int m = 0; m < 8; m++)
            {
                Masquer(modules, fixe, taille, m);
                DessinerFormat(modules, fixe, taille, formatNiveau, m);
                long p = Penalite(modules, taille);
                if (p < meilleurePenalite) { meilleurePenalite = p; meilleurMasque = m; }
                Masquer(modules, fixe, taille, m);   // le masque est un XOR : on l'enlève
            }
            Masquer(modules, fixe, taille, meilleurMasque);
            DessinerFormat(modules, fixe, taille, formatNiveau, meilleurMasque);
            return modules;
        }

        static void Ajouter(List<bool> bits, int valeur, int longueur)
        {
            for (int i = longueur - 1; i >= 0; i--) bits.Add(((valeur >> i) & 1) != 0);
        }

        /// <summary>Nombre de modules disponibles pour les données et la correction.</summary>
        static int ModulesDonnees(int v)
        {
            int n = (16 * v + 128) * v + 64;
            if (v >= 2)
            {
                int a = v / 7 + 2;
                n -= (25 * a - 10) * a - 55;
                if (v >= 7) n -= 36;
            }
            return n;
        }

        // --- Reed-Solomon sur GF(256), polynôme 0x11D ---
        static int Mul(int x, int y)
        {
            int z = 0;
            for (int i = 7; i >= 0; i--)
            {
                z = (z << 1) ^ ((z >> 7) * 0x11D);
                z ^= ((y >> i) & 1) * x;
            }
            return z;
        }

        static byte[] Diviseur(int degre)
        {
            var r = new byte[degre];
            r[degre - 1] = 1;
            int racine = 1;
            for (int i = 0; i < degre; i++)
            {
                for (int j = 0; j < degre; j++)
                {
                    r[j] = (byte)Mul(r[j], racine);
                    if (j + 1 < degre) r[j] ^= r[j + 1];
                }
                racine = Mul(racine, 0x02);
            }
            return r;
        }

        static byte[] Reste(byte[] donnees, int debut, int longueur, byte[] diviseur)
        {
            var r = new byte[diviseur.Length];
            for (int k = 0; k < longueur; k++)
            {
                int facteur = donnees[debut + k] ^ r[0];
                Array.Copy(r, 1, r, 0, r.Length - 1);
                r[r.Length - 1] = 0;
                for (int i = 0; i < r.Length; i++) r[i] ^= (byte)Mul(diviseur[i], facteur);
            }
            return r;
        }

        static byte[] AjouterCorrection(byte[] donnees, int version, int eccLong, int nbBlocs)
        {
            int brut = ModulesDonnees(version) / 8;
            int nbCourts = nbBlocs - brut % nbBlocs;
            int longCourt = brut / nbBlocs;
            byte[] diviseur = Diviseur(eccLong);
            var blocs = new byte[nbBlocs][];
            int k = 0;
            for (int i = 0; i < nbBlocs; i++)
            {
                int nDat = longCourt - eccLong + (i < nbCourts ? 0 : 1);
                byte[] ecc = Reste(donnees, k, nDat, diviseur);
                var bloc = new byte[longCourt + 1];
                // un bloc court garde une case vide à la fin de ses données (sautée à l'entrelacement)
                Array.Copy(donnees, k, bloc, 0, nDat);
                Array.Copy(ecc, 0, bloc, longCourt + 1 - eccLong, eccLong);
                k += nDat;
                blocs[i] = bloc;
            }
            var res = new List<byte>(brut);
            for (int i = 0; i < longCourt + 1; i++)
                for (int j = 0; j < nbBlocs; j++)
                    if (i != longCourt - eccLong || j >= nbCourts) res.Add(blocs[j][i]);
            return res.ToArray();
        }

        // --- motifs fixes ---
        static void Poser(bool[,] modules, bool[,] fixe, int x, int y, bool noir)
        {
            modules[y, x] = noir;
            fixe[y, x] = true;
        }

        static void DessinerMotifs(bool[,] modules, bool[,] fixe, int version, int taille)
        {
            for (int i = 0; i < taille; i++)
            {
                Poser(modules, fixe, 6, i, i % 2 == 0);
                Poser(modules, fixe, i, 6, i % 2 == 0);
            }
            int[][] reperes = { new[] { 3, 3 }, new[] { taille - 4, 3 }, new[] { 3, taille - 4 } };
            foreach (var r in reperes)
                for (int dy = -4; dy <= 4; dy++)
                    for (int dx = -4; dx <= 4; dx++)
                    {
                        int d = Math.Max(Math.Abs(dx), Math.Abs(dy));
                        int x = r[0] + dx, y = r[1] + dy;
                        if (x >= 0 && x < taille && y >= 0 && y < taille) Poser(modules, fixe, x, y, d != 2 && d != 4);
                    }
            int[] pos = PositionsAlignement(version);
            int n = pos.Length;
            for (int i = 0; i < n; i++)
                for (int j = 0; j < n; j++)
                {
                    if ((i == 0 && j == 0) || (i == 0 && j == n - 1) || (i == n - 1 && j == 0)) continue;
                    for (int dy = -2; dy <= 2; dy++)
                        for (int dx = -2; dx <= 2; dx++)
                            Poser(modules, fixe, pos[i] + dx, pos[j] + dy, Math.Max(Math.Abs(dx), Math.Abs(dy)) != 1);
                }
            if (version >= 7)
            {
                int rem = version;
                for (int i = 0; i < 12; i++) rem = (rem << 1) ^ ((rem >> 11) * 0x1F25);
                int b = version << 12 | rem;
                for (int i = 0; i < 18; i++)
                {
                    bool noir = ((b >> i) & 1) != 0;
                    int a = taille - 11 + i % 3, c = i / 3;
                    Poser(modules, fixe, a, c, noir);
                    Poser(modules, fixe, c, a, noir);
                }
            }
        }

        static int[] PositionsAlignement(int version)
        {
            if (version == 1) return new int[0];
            int n = version / 7 + 2;
            int pas = (version * 4 + n * 2 + 1) / (n * 2 - 2) * 2;
            var r = new int[n];
            r[0] = 6;
            int p = version * 4 + 10;
            for (int i = n - 1; i >= 1; i--) { r[i] = p; p -= pas; }
            return r;
        }

        static void DessinerFormat(bool[,] modules, bool[,] fixe, int taille, int niveau, int masque)
        {
            int data = niveau << 3 | masque;
            int rem = data;
            for (int i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >> 9) * 0x537);
            int b = (data << 10 | rem) ^ 0x5412;
            Func<int, bool> bit = i => ((b >> i) & 1) != 0;
            for (int i = 0; i <= 5; i++) Poser(modules, fixe, 8, i, bit(i));
            Poser(modules, fixe, 8, 7, bit(6));
            Poser(modules, fixe, 8, 8, bit(7));
            Poser(modules, fixe, 7, 8, bit(8));
            for (int i = 9; i < 15; i++) Poser(modules, fixe, 14 - i, 8, bit(i));
            for (int i = 0; i < 8; i++) Poser(modules, fixe, taille - 1 - i, 8, bit(i));
            for (int i = 8; i < 15; i++) Poser(modules, fixe, 8, taille - 15 + i, bit(i));
            Poser(modules, fixe, 8, taille - 8, true);   // le module toujours noir
        }

        static void DessinerDonnees(bool[,] modules, bool[,] fixe, int taille, byte[] donnees)
        {
            int i = 0;
            for (int droite = taille - 1; droite >= 1; droite -= 2)
            {
                if (droite == 6) droite = 5;
                for (int v = 0; v < taille; v++)
                    for (int j = 0; j < 2; j++)
                    {
                        int x = droite - j;
                        bool monte = ((droite + 1) & 2) == 0;
                        int y = monte ? taille - 1 - v : v;
                        if (!fixe[y, x] && i < donnees.Length * 8)
                        {
                            modules[y, x] = ((donnees[i >> 3] >> (7 - (i & 7))) & 1) != 0;
                            i++;
                        }
                    }
            }
        }

        static void Masquer(bool[,] modules, bool[,] fixe, int taille, int m)
        {
            for (int y = 0; y < taille; y++)
                for (int x = 0; x < taille; x++)
                {
                    if (fixe[y, x]) continue;
                    bool inverser;
                    switch (m)
                    {
                        case 0: inverser = (x + y) % 2 == 0; break;
                        case 1: inverser = y % 2 == 0; break;
                        case 2: inverser = x % 3 == 0; break;
                        case 3: inverser = (x + y) % 3 == 0; break;
                        case 4: inverser = (x / 3 + y / 2) % 2 == 0; break;
                        case 5: inverser = x * y % 2 + x * y % 3 == 0; break;
                        case 6: inverser = (x * y % 2 + x * y % 3) % 2 == 0; break;
                        default: inverser = ((x + y) % 2 + x * y % 3) % 2 == 0; break;
                    }
                    if (inverser) modules[y, x] = !modules[y, x];
                }
        }

        /// <summary>Pénalités de la norme (suites, carrés 2x2, faux repères, équilibre noir/blanc).</summary>
        static long Penalite(bool[,] m, int taille)
        {
            long p = 0;
            for (int sens = 0; sens < 2; sens++)
                for (int a = 0; a < taille; a++)
                {
                    int suite = 0;
                    bool prec = false;
                    int motif = 0;
                    for (int b = 0; b < taille; b++)
                    {
                        bool c = sens == 0 ? m[a, b] : m[b, a];
                        if (b > 0 && c == prec) suite++;
                        else { if (suite >= 5) p += 3 + (suite - 5); suite = 1; prec = c; }
                        motif = ((motif << 1) | (c ? 1 : 0)) & 0x7FF;
                        if (b >= 10 && (motif == 0x5D0 || motif == 0x05D)) p += 40;   // 1011101 0000 ou l'inverse
                    }
                    if (suite >= 5) p += 3 + (suite - 5);
                }
            for (int y = 0; y < taille - 1; y++)
                for (int x = 0; x < taille - 1; x++)
                {
                    bool c = m[y, x];
                    if (c == m[y, x + 1] && c == m[y + 1, x] && c == m[y + 1, x + 1]) p += 3;
                }
            int noirs = 0;
            foreach (bool c in m) if (c) noirs++;
            int total = taille * taille;
            int k = (Math.Abs(noirs * 20 - total * 10) + total - 1) / total - 1;
            p += Math.Max(0, k) * 10;
            return p;
        }
    }
}
