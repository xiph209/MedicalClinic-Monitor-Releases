# Reel Q&A „Endometrioza: 3 întrebări pe care mi le puneți des”

**Format:** vertical 9:16 (1080×1920), aproximativ 55–60 s
**Sursa conținutului:** Healthwise.ro, „Am endometrioză: ce înseamnă? Întrebări și răspunsuri” (28.10.2026, verificat medical). Textul este reformulat, nu preluat ad litteram.
**Referințe științifice:** ghidul ESHRE 2022 pentru endometrioză; Nnoaham et al., *Fertil Steril* 2011 (întârzierea medie a diagnosticului).

---

## 1. Scenariul de lipit în HeyGen

În HeyGen fiecare segment devine o **scenă separată**. Cifrele sunt scrise în litere, ca vocea să le pronunțe corect.

| # | Scenă | Text rostit (de lipit în HeyGen) |
|---|---|---|
| 0 | Hook | Endometrioza afectează aproximativ una din zece femei. Și totuși, diagnosticul întârzie, în medie, aproape șapte ani. Iată trei întrebări pe care mi le puneți des. |
| 1 | Întrebarea 1: *Durerea menstruală puternică este normală?* | Nu, dacă vă oprește din viața obișnuită. Durerea care vă ține în pat, vă face să lipsiți de la serviciu sau nu cedează la antiinflamatoare trebuie evaluată, nu suportată. |
| 2 | Întrebarea 2: *Ecografia a ieșit normală. Deci nu am endometrioză?* | Nu neapărat. Ecografia arată chisturile și formele profunde, dar leziunile superficiale, adesea foarte dureroase, de obicei nu se văd. Și nici un CA-125 normal nu exclude boala. |
| 3 | Întrebarea 3: *Dacă fac un copil, trece endometrioza?* | Nu. Sarcina nu este un tratament, iar durerea revine adesea după naștere. Vestea bună: endometrioza nu înseamnă automat infertilitate. Dacă vă doriți un copil, discutați devreme cu medicul. |
| 4 | Outro / CTA | Endometrioza nu se vindecă definitiv, dar se poate controla. Lăsați-mi întrebarea voastră în comentarii. |

**Cum citiți întrebarea:** avatarul nu rostește întrebarea, ea apare pe ecran, pe cardul Q&A. Dacă preferați să fie rostită și ea, adăugați-o la începutul scenei, urmată de o pauză (`<break time="0.6s"/>`).

---

## 2. Setări HeyGen

1. **Avatar:** *Digital Twin / Instant Avatar* creat din propria filmare (2–5 min, lumină frontală, privire în cameră, fundal neutru). HeyGen cere și un **video de consimțământ** înregistrat de dumneavoastră.
2. **Voce:** clona vocii proprii (din același material) sau o voce în limba română. Viteza 1.0×, iar stabilitatea mai mare pentru un ton calm, medical.
3. **Proiect nou → Portrait 9:16 (1080×1920).**
4. **Încadrare:** plan mediu (de la piept în sus). Ochii avatarului trebuie să stea în **treimea de mijloc** a cadrului, pentru că sus apare cardul cu întrebarea, iar jos subtitrările.
5. **Fundal:** cabinet sau fundal neutru, deschis la culoare. **Fără** subtitrări și fără texte HeyGen, pentru că acestea se adaugă în montaj.
6. **Export:** MP4 1080p și **fișierul de subtitrări SRT** (opțiunea *Captions → Download SRT*), folosit pentru sincronizarea exactă.

---

## 3. Montajul (automat)

```bash
python3 render_qa.py script_qa.json heygen_export.mp4 reel_final.mp4 --srt heygen_export.srt
```

Montajul adaugă:

- bara de progres pe segmente (sus);
- eticheta cu numele, specialitatea și mențiunea **„Avatar generat AI”**;
- cardul animat Q&A cu întrebarea curentă și chip-ul galben cu ideea-cheie;
- subtitrări mari, de câte 1–3 cuvinte, cu termenii-cheie evidențiați cu galben (galbenul este culoarea de conștientizare a endometriozei);
- disclaimerul medical, permanent, jos.

Culorile, numele și textele se modifică din `script_qa.json`.

---

## 4. Descriere propusă pentru postare

> Durerea menstruală care vă oprește din viață **nu este normală**. 💛
> Am răspuns la 3 întrebări pe care le aud des în cabinet despre endometrioză:
> 1️⃣ Este normală durerea menstruală puternică?
> 2️⃣ Dacă ecografia e normală, pot avea totuși endometrioză?
> 3️⃣ Trece endometrioza după o sarcină?
>
> Aveți o întrebare? Scrieți-o în comentarii și răspund în episodul următor.
>
> Surse: ghidul ESHRE 2022; Nnoaham et al., Fertil Steril 2011.
> *Informații generale, cu scop educativ. Nu înlocuiesc consultul medical. Video realizat cu avatar digital generat AI.*
>
> #endometrioza #ginecologie #sanatateafemeii #durerementruala #intrebarisiraspunsuri

---

## 5. Conformitate (de verificat înainte de publicare)

- **Regulamentul (UE) 2024/1689 (AI Act), art. 50:** conținutul audio-video generat sau manipulat cu AI care înfățișează o persoană reală trebuie marcat ca atare. De aceea apar eticheta pe ecran și mențiunea din descriere.
- **Codul de deontologie medicală al CMR:** informarea publicului trebuie să fie obiectivă și educativă. Scenariul nu conține promisiuni de rezultat, comparații cu alți medici sau îndemnuri la servicii, ci doar invitația de a pune întrebări.
- **Legea nr. 46/2003 și GDPR:** comentariile cu date personale de sănătate nu se discută public. Răspunsul recomandat este „vă rog să mă contactați pentru un consult”.
- **Drepturile de autor:** textul este reformulat după articolul Healthwise. Dacă doriți să îl citați explicit, menționați sursa în descriere.
