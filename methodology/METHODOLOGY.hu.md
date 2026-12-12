# A jel módszertana

Verzió: 2.4.2 (kockázati jelzés: r1; adattermék: p1, p2, p3)
Rögzítve: 2026-11-15, a felhasználó jóváhagyásával (hatályos: 2026-11-16, az aznapi napi futástól, a 2.4.0-val és a 2.4.1-gyel együtt)

Ez a fájl a jel pontos szabályait rögzíti. A napi lenyomat (data/fingerprints) minden nap tartalmazza
ennek a fájlnak a SHA-256 lenyomatát is, és a Bitcoin-időbélyeg ezt is igazolja. Így bizonyítható, hogy egy
szabály az eredmény előtt volt rögzítve, nem utólag igazítottuk. A fájl tartalmát nem kell nyilvánossá
tenni ahhoz, hogy a lenyomat igazoljon: később bárki ellenőrizheti, hogy a közzétett szöveg azonos-e a
rögzítettel.

## Verziózási szabályok

- **Fő verzió (X.0.0):** megváltozik, mit jelent a jel (új komponens, küszöb, a szintek szabálya). A régi
  és az új track record nem vonható össze; a hatékonyságot verziónként mutatjuk.
- **Alverzió (1.X.0):** bővül a lefedettség, a jel jelentése azonos (új protokoll, új mért tartói út, új
  mező).
- **Javítás (1.0.X):** hibajavítás. Ha egy múltbeli közzétett értéket megváltoztat, azt a változásnapló
  nyíltan jelöli.
- Változás csak előre irányul: a szabályt élesítés ELŐTT ide kell írni, az új verziószámmal és a
  hatálybalépés dátumával. Múltbeli eredményhez igazítani tilos.
- Új komponens hatékonysági állítást csak saját élő időszak után kaphat; a visszamért eredménye
  „múltbeli teszt” címkét kap.
- Fő verziónál a régi verzió átmeneti ideig párhuzamosan fut (az x402 indulása után).
- **Különálló kimenet (2.2.0-tól):** új, a meglévő jeltől különálló kimenet (pl. kockázati jelzés) saját sorszámot
  kap (r1, r2, …), saját eredménysorral; a meglévő jel verzióját és eredménysorát nem érinti. Ha egy új elem a
  meglévő jel kiválasztását vagy szintjét módosítja, az továbbra is fő verzió.
- **Áremelés (2.2.0-tól)** csak akkor LEHETSÉGES, ha MINDKÉT feltétel teljesül – a teljesülés az emelést megengedi,
  nem írja elő:
  (1) **Kereslet:** az előző 30 napban legalább **100 visszatérő fizető cím**. Visszatérő fizető cím = olyan cím,
      amelytől az előző 30 napban legalább két különböző UTC-napon érkezett fizetés a fogadócímre (x402: az
      USDC-átutalás küldője), láncon mérve. Nem számít: a saját és a teszt-címek. Egy cím nem feltétlenül egy
      ügynök; a mérhető mennyiség a cím.
  (2) **Bizonyíték:** B vagy A ítélet az ÉLŐ eredménysoron az érintett szinten, VAGY érdemben nagyobb lefedettség
      (új alverzió, amelytől az árazott tokenek napi mediánja legalább 10%-kal nő, vagy új lánc).
  Az emelést legalább 30 nappal előre bejelentjük (`price_change_notice` mező minden válaszban), indokkal; a
  bejelentéskor a megszámolt címek listája nyilvános. Árcsökkentés bármikor, bejelentés nélkül. Alternatíva továbbra
  is a rétegzés (az alap adat olcsó marad).

## Az aktuális verzió (2.4.2) szabályai

### Mérés
- Forrás: kizárólag az Ethereum-lánc (saját Alchemy-végpont, nyilvános végpontok tartaléknak).
- Naponta egy rögzített blokkon (~03:40 UTC) mérjük a 11 protokoll token-MENNYISÉGÉT (Aave v3, SparkLend,
  Compound v3, Morpho Blue, Uniswap v4, Lido, Rocket Pool, ether.fi, Ethena, Sky, Maple).
- Árak (2.1.0): láncon mért ár, ablakonként (6 óra, 2 óra, 1 óra, 30 perc; a leghosszabb, amelyet a jelölt
  likviditás legalább fele tud). Források:
  (a) Uniswap v3 beépített időátlag; Uniswap v2, SushiSwap és (2.2.0-tól) ShibaSwap összesített ár (ShibaSwap-gyár
      0x115934131916C8b277DD010Ee02de363c09d037c, láncon igazolva 2026-11-02);
  (a2) (2.2.0-tól) Aero koncentrált likviditású (CL) poolok: gyár 0xf4fd2e6c5b60c5b365cd1b96dd6245e6d60414c2 (láncon
      igazolva 2026-11-02); a poolokat – mint a v3-nál – a gyártól kérdezzük le tokenpáronként
      (`getPool(a, b, tickSpacing)`), a gyár által a mérési blokkon engedélyezett összes tickSpacing-értékre
      (`tickSpacings()`); a pool azonosítója a tokenpár és a tickSpacing; ár a beépített időátlagból (`observe`, a v3-mal
      azonos, ugyanazzal a mintavételes kiegészítéssel), mélység az aktív likviditásból, a tickhatárokon átlépve (a
      gauge-ba stakelt likviditás ennek része); díjszűrő: a pool aktuális díja (`fee()`) ≤ 1%;
  (b) Uniswap v4: csak HOOK NÉLKÜLI pool (a hook saját árazást valósíthat meg); a poolok a PoolManager
      létrehozási (Initialize) eseményeiből vezetett nyilvántartásból (data/pool_registry.csv), csak a mérés
      előtt legalább 1 800 blokkal (6 órával) létrehozottak, és (2.4.1-től kimondva) a díjuk legfeljebb 1%;
  (c) mintavételes időátlag, ahol nincs beépített (v4), vagy az nem ér vissza mind a négy ablakra (v3, kevés
      tárolt megfigyelés): az utolsó 6 órát 48 egyenlő szeletre osztjuk, szeletenként egy blokkot sorsolunk a
      mérési blokk hash-éből, és ablakonként a minták árának MEDIÁNJA az ár. (2.4.1-től pontosan, hogy bárki
      újraszámolhassa:) B = a mérési blokk, i = 0…47; az i. szelet: [B − 1 800 + 1 + ⌊i · 1 800 / 48⌋,
      B − 1 800 + ⌊(i + 1) · 1 800 / 48⌋]; a szeleten belüli blokk: az alsó határ + (az SHA-256(a B blokk 32 bájtos
      hash-e ‖ i 4 bájton, big-endian) első 8 bájtja big-endian egészként) mod a szelet hossza (a két határ
      közötti blokkok száma). A minták száma ablakonként: 6 óra: 48, 2 óra: 16, 1 óra: 8, 30 perc: 4. Egy ablak csak akkor érvényes, ha a mintáinak legalább
      75%-a megvan. A beépített időátlagot a minta nem írja felül.
  Közös szűrők minden poolra: ±2%-os aktív mélység legalább 500 $ poolonként és 1 000 $ tokenenként; a 12 óránál
  régebben forgalmazott pool ára nem használható (v4-ben: ha az ára 12 órája nem változott); a likviditással
  súlyozott mediántól 3%-nál jobban eltérő pool kiesik; ha a megmaradók a likviditás 2/3-át sem adják, nincs ár.
  Likviditási besorolás: erős (≥ 50 ezer $ ±2%-os mélység) / közepes (≥ 10 ezer $) / gyenge. (2.4.0-tól) A besorolás és a
  közölt ±2%-os kapacitás a token TELJES mélységéből jön: az árazó poolok mélysége + a kiegészítő poolok hozzájárulása.
  Kiegészítő pool: a token olyan poolja a fenti DEX-eken (Uniswap v3, Aero CL, Uniswap v2, SushiSwap, ShibaSwap, hook
  nélküli v4), amelynek a másik oldala is a listánkon lévő token; mindkét token aznapi ára a saját pooljainkból jön
  (időátlag vagy mintavétel – nem ráta, vault, 1:1, Curve vagy definíció); egyik oldal sem kvóta (USDC, USDT, WETH / natív
  ETH, DAI, USDS – ezek párjai a másik token árazó poolja); és a pool nem szerepel a token árában (a 2. körben árazott token
  kereszt-kvótás poolja az árában van, annak nem kiegészítő). Szűrők: díj ≤ 1%; v4: hook nélküli, legalább 1 800 blokkja
  létező; aktív – az ára (sqrtPrice) 12 órán belül változott (v2: a tartalék 12 órán belül frissült); a pool pillanatnyi
  ára legfeljebb 3%-kal tér el a két token saját árának arányától; a hozzájárulás legalább 500 $. Hozzájárulás: ugyanaz a
  ±2%-os számítás, mint az árazó poolnál (a tickhatárokon átlépve), a két irány közül a KISEBBIK, mindkét oldal a SAJÁT
  aznapi árán dollárban; ugyanaz a szám mindkét tokennél. Így egy token sem kap többet a saját oldalánál, és a két
  tokennek adott rész összege legfeljebb a pool ±2%-os értéke (a minőségkapu poolonként ellenőrzi). Olvashatatlan pool nem
  számít (a mélység így soha nem túloz); ha a teljes menet elbukik, a kiegészítés aznap „nem mért”, a mélység és a
  besorolás az árazó poolokból jön, és a minőségkapu figyelmeztet. A kiegészítő poolok az árat, az ár 1 000 $-os minimumát
  és a kereszt-kvóta jogosultságát nem érintik. Poolonkénti tábla (a kimaradt poolok okkal): data/depth_extra_latest.csv.
  Kvóták: 1. kör – USDC (= 1 $), USDT, WETH (a v4-ben a natív ETH is, 1:1), DAI, USDS. 2. kör (kereszt-kvóta) –
  az 1. körben „erős” vagy „közepes” besorolású tokenek (az árazó poolok mélységéből); ezek ára az 1. körös marad, a többi token a közvetlen és
  a kereszt-poolok együtteséből kap árat, a kvóta azonos ablakú árával. Egy lépcső (kereszt-áron árazott token
  nem kvóta). (2.3.3-tól) Egy pool egy token árában és mélységében legfeljebb egyszer számít (a pool címe alapján), akkor
  is, ha közvetlen és kereszt-kvótaként is megtalálható. (2.4.1-től kimondva) A kvóták saját ára a beépített időátlagú
  poolokból (Uniswap v3, Aero CL, v2, SushiSwap, ShibaSwap) jön, v4 és mintavétel nélkül: az USDT az USDC-vel, a WETH és
  a DAI az USDC-vel és az USDT-vel szemben; a USDS kvótaként a DAI azonos ablakú árát kapja (protokoll szerinti 1:1).
  Tartalék, ha nincs piaci ár: protokoll-ráta (LST-k; 2.1.0-tól a Lido wstETH is: stEthPerToken × ETH-ár),
  Rocket Pool oDAO-ár, Curve-orákulum ((2.4.1-től kimondva) csak kétérmés pool; a mélysége a kisebbik oldal dollárértékének
  10%-a), ERC-4626 vault-ráta, protokoll szerinti 1:1 átváltás. (2.3.3-tól pontosítva) Tartalék
  ár csak akkor használható, ha a tokennek a szűrők után nincs piaci poolja (hiányzó vagy túl vékony likviditás). Ha vannak
  piaci poolok, de az áruk nem egyezik (a mediánnal egyezők a likviditás 2/3-át sem adják: ELTÉRÉS), a token aznap NEM kap
  tartalék árat: az ár „nem mért”, és a minőségkapu figyelmeztet. A tartalék ár a piac hiányát pótolja, a piac
  ellentmondását nem írhatja felül. A protokoll-áras és a gyenge besorolású token nem tagja az indexnek.
  (2.4.2-től kimondva) Hálózati hiba nem változtatja meg a mérést. Ha egy szükséges lekérdezésre minden végpont hibát
  ad (újrapróbálás után is), az érintett token aznap „nem mért”, és vele minden token, amelynek a mérése rá épül (kvóta,
  kereszt-kvóta, a levezetés alapeszköze, Curve-kvóta): kevesebb poolból, kevesebb mintából, a kvóta nélkül vagy
  tartalék módszerrel ilyenkor nem adunk árat (a tartalék ár a piac HIÁNYÁT pótolja, a hálózati hiba nem az). Ha egy
  1. körös kvóta (USDT, WETH, DAI) nem mérhető, a nap árazása nem készül el (a napi futás megismétlendő). Hiányzó minta
  csak a lánc válasza lehet (a pool azon a blokkon még nem létezett), a hálózati hiba nem az. Hálózati hibás token
  mellett a kiegészítő mélység aznap „nem mért”. A visszamérésben hálózati hiba miatt nem mért nap nem szerepelhet:
  újramérjük. Hiba nélküli futásban az eredmény bájtra azonos, bármelyik végpont válaszolt.
  Lefedettségi korlát (nem figyelt): Balancer, Fraxswap és egyéb DEX-ek, hookos v4 poolok, (2.2.0-tól kimondva)
  orákulum-alapú AMM-ek (a pool ára külső árreferenciát követ, pl. Metric), olyan párok, amelyeknek a másik oldala
  nincs a saját eszközlistánkon.

### Komponensek
1. **Tőkebeáramlás (árszemleges):** a mennyiségváltozás állandó (a mai) áron értékelve, 1/7/14 napos
   ablakban, protokoll-szinten. A részhalmaz-vaultok (Ethena sUSDe, Sky sUSDS) nem számítanak a protokoll
   összegébe.
2. **Saját altcoin-index:** egyenlő súlyú, naponta láncolt index a figyelőlista „signal” és „index”
   szerepű tokenjeiből; gyenge likviditású token nem tag.
3. **Relatív erő (RS):** a token N napos hozama mínusz az index N napos hozama, százalékpontban.
4. **Flow–ár rés:** gap_pp = 7 napos nettó beáramlás % − 7 napos RS pp.
5. **Nettó tartói érték (USD/év):** égetés + visszavásárlás + tartóknak fizetett kifizetés, 30 napos
   ablakból évesítve, mínusz hígulás. A hígulás két része:
   (a) kibocsátás: csak igazolt kibocsátásból (VERIFIED_EMISSIONS, jelenleg üres); nem nőtt kínálat → 0;
       ismeretlen okból nőtt kínálat → nem mért;
   (b) kincstári / vesting kiáramlás: a protokoll láncon igazolt kincstári címeiről (TREASURY_HOLDERS) más
       címre (nem egymás közé, nem égetésre) ment token az elmúlt 12 hónapban, felszorzás nélkül, mai áron.
       (2.3.0-tól) A kincstár részének számít az **igazoltan protokoll-irányítású tároló** is (pl. a kincstár
       tulajdonában lévő delegálási szerződés; `data/protocol_vaults.csv`, bizonyítékkal és a láncon igazolás
       napjával): a kincstárból ide menő token nem hígulás, innen forgalomba menő igen. Amíg egy tároló nincs
       igazolva, a kincstárból oda menő token hígulás.
       (2.3.4-től) Nem hígulás a kincstárból egy **igazolt tartói jutalom-elosztóba** menő token
       (`data/holder_reward_distributors.csv`: token, az elosztó címe, a tartói jutalom-szerződés címe, bizonyíték, a
       láncon igazolás napja; az elosztót a protokoll saját on-chain címtára nevezi meg, és láncon igazolt, hogy a tokent a
       jutalom-szerződésbe továbbítja). Két korlát, hogy kibocsátott vagy vestinges token ne számolódhasson el
       „jutalomként”: (1) legfeljebb annyi, amennyi ugyanabban a 12 hónapban a körön kívülről (piaci vásárlásból) a
       kincstárba érkezett; (2) ami az elosztóról nem a nyilvántartott jutalom-szerződésbe megy, az hígulás. Indok: a
       visszavásárolt és a tartóknak kiosztott token értéke a visszavásárlásnál már tartói értékként számít; a kiosztását
       hígulásnak venni kétszeres levonás. Bejegyzés nélkül a kincstárból oda menő token hígulás; hibás nyilvántartásnál a
       hígulás nem mért.
       Igazolt kincstár-lista nélkül, vagy hibás mérésnél a hígulás nem mért → a nettó tartói érték nem mért.
   **Tartói utak (2.3.0-tól).** Tartói értéknek csak a nyilvántartott, igazolt út számít (`data/holder_paths.csv`:
   token, típus – égetés / visszavásárlás / tartói kifizetés –, címek, a bizonyíték forrása, a láncon igazolás
   napja, állapot, várt ütem; bizonyíték nélküli sor nem kerülhet be). Minden figyelt tokent felveszünk, amelynek
   dokumentált, láncon követhető útja van – függetlenül attól, hogy ez a szintjét javítja vagy rontja.
   (1) Egy vásárlás akkor számít, amikor a token először érkezik KÍVÜLRŐL az út igazolt protokoll-címére
       (végrehajtó, visszavásárló Safe, kincstár); a protokoll ismert címei közötti további mozgás nem számít újra
       (nincs kettős számolás), a 0x0-ból érkező (mintelt) token nem vásárlás. 30 nap, évesítve, mai áron. Az út
       végpontjának igazoltan tartói értéknek kell lennie: égetés, a protokoll kincstárában tartás, vagy kifizetés
       a token tartóinak.
   (2) Nem számít: ha a vett token a felhasználókhoz kerül vissza (cashback, ösztönző, jutalom nem-tartóknak), vagy
       a végpont nem követhető (másik lánc); ilyenkor a token tartói értéke „nem mért”, indokkal.
   (3) Égetés: csak protokollhoz kötött égetés (az út címéről 0x0-ra / 0x…dead-re); a meg nem magyarázott
       kínálatcsökkenés „nem mért”. (2.3.3-tól) UNI: csak a díjkapcsoló égetése számít. Ez kétféle lehet: (a) a mainnet-
       Firepit égetése, amelyet arról ismerünk fel, hogy a tranzakcióban a mainnet TokenJar eszközt ad ki; (b) kanonikus
       híd-kivétel a 0x…dead címre, amelynek az L2-oldali feladója egy nyilvántartott L2-releaser. A nyilvántartás:
       `data/uni_burn_routes.csv`, a Uniswap hivatalos címlistájából, bizonyítékkal és a láncon igazolás napjával. A 0x…dead
       címre más úton érkező UNI nem tartói érték: külön, tájékoztató mezőben jelenik meg (`other_burn_30d`, darab, évesítés
       nélkül), és a szintbe nem számít. Ha az égetések összege nem egyezik a dead-egyenleg növekedésével, az UNI tartói
       értéke „nem mért”.
   (4) Tartói kifizetés más eszközben (pl. ETH a stakereknek): a kifizetés napján mért áron, 30 napos ablakból
       évesítve, csak nyilvántartott, igazolt úton.
   (5) Csend: ha egy út a várt ütemének kétszeresénél régebben néma, és a napi útkereső ugyanannál a tokennél
       kapcsolt jelöltet talál → „nem mért (lehetséges költözés)” + „BEAVATKOZÁS SZÜKSÉGES!”; kapcsolt jelölt nélkül
       a 30 napos mért összeg számít, és ha ez 0 → igazolt 0 („szünetel”). Nem nyilvántartott úton a nulla talált
       érték továbbra is nem mért (nem 0). (2.3.2-től) Ha az útkereső aznap nem futott le, nem tudható, van-e kapcsolt
       jelölt: a néma út aznap „nem mért (az útkereső ma nem futott)”, nem igazolt 0 – az ismeretlen nem „nincs”.
   (6) Kapcsolt jelölt (láncon): legalább 2 különböző UTC-napon, legalább 25 000 $ értékben vett DEX-ből, a vettnek
       legfeljebb 10%-át adta el, és a fizetőeszköze 1 lépéssel vissza a protokoll ismert címéről jön, VAGY a vett
       token 1 lépéssel előre az út egy címére / égetésre megy; kiegészítő jel: szerződés / Safe. Kapcsolat nélküli
       rendszeres vevő csak tájékoztatás. (2.3.3-tól) A szűrést minden olyan vevőre elvégezzük, amely a mennyiségi feltételt
       (≥ 2 UTC-nap, ≥ 25 000 $) teljesíti, tokenenként legfeljebb 60 vevőre. Az átutalásokat forrásonként legfeljebb
       20 000 tételig lapozzuk. Ha a vizsgálat nem teljes (60-nál több jelölt, vagy a lapozási korlát elérve), aznap nem
       tudható, van-e kapcsolt jelölt. Ilyenkor a néma út „nem mért (az útkereső vizsgálata csonka)”, nem igazolt 0.
   Végrehajtói vásárlásnál az ár legfeljebb ±20%-kal térhet el a piactól; az
   árat a végrehajtó párosított ügyleteiből számoljuk (az i-edik tokenátvétel az i-edik, utána következő
   stETH-kifizetéssel, 60 napos visszatekintéssel). Ha az ellenőrzés nem megy át vagy nem végezhető el, a
   tartói érték aznap nem mért (figyelmeztetés), nem hiba.
   A tartói érték összetevőinek mérési hibája figyelmeztetés (nem mért), nem állítja le a közzétételt.

### Jelöltek és szintek
- (2.3.3-tól kimondva) Jogosultság: csak „signal” szerepű, piaci árral bíró, nem gyenge likviditású (±2%-on ≥ 10 ezer $)
  token kaphat szintet és r1-et. A többi token sora megmarad, mert az adat mért, de `flagged = 0` és `risk_flag = 0`, és a
  `tier_reason` kiírja az okot („nem jogosult: gyenge likviditás” / „nem jogosult: protokoll-ár”). A visszamérés és az élő
  eredménysor véletlen kiválasztása ugyanebből a jogosult körből húz.
- Jel: 7 napos nettó beáramlás ≥ 2% ÉS gap_pp ≥ 5. (2.4.1-től) A küszöbökkel a közzétett, két tizedesre kerekített értéket
  (flow_7d_pct, gap_pp) vetjük össze – a kiírt „5.00” rés mindig eléri a küszöböt. Ezen belül három szint:
- **3 – erős:** nettó tartói érték > 0 (a tartókhoz több érték jut, mint amennyi hígulás éri őket).
- **2 – jelölt (bruttó értékteremtő):** bruttó tartói érték > 0, de a nettó ≤ 0 vagy nem mért.
- **1 – figyelendő:** nincs mért pozitív tartói érték (csak tőkemozgás és ár-eltérés).
- Minden jel mellé szöveges indok jár (`tier_reason`): a bruttó, a kiáramlás és a nettó érték számmal.
- A visszamérés minden szintet KÜLÖN értékel; amelyik szint nem bizonyít (nem veri az indexet és a
  véletlen kiválasztást), arról nem állítjuk, hogy jel, csak tájékoztató adat marad.
- Kiegészítő (nem szűrő) mezők: pozitív napok a 7-ből, legnagyobb hozzájáruló eszköz aránya, kínálat
  7 napos változása (> 1% = hígulás-figyelmeztetés), ±2%-os árhatású kapacitás USD-ben.

### Kockázati jelzés: kiáramlás–ár rés (r1, külön kimenet, 2.2.0-tól)
- Leíró, mért állapot: „a protokollból tőke áramlik ki, a token ára az indexhez képest még nem követte”. **Nem
  eladási jel, nem tanács.** A kimenetben tiltott szavak: sell, short, exit, target, buy. Mező: `outflow_price_gap`.
- Kiváltó feltétel (ugyanazok a bemenetek, mint a jelnél, (2.4.1-től) ugyanígy a közzétett, két tizedesre kerekített
  értékkel): 7 napos nettó beáramlás ≤ −2% ÉS gap_pp ≤ −5. Ugyanaz a
  jogosultság, mint a jelnél (csak „signal” szerepű, nem gyenge likviditású, piaci árral bíró token).
- **R2 – súlyosbított:** a kiváltó feltétel ÉS (nettó tartói érték < 0 VAGY a kínálat 7 napos változása > 1%).
  **R1 – alap:** a kiváltó feltétel, súlyosbító tényező nélkül. „Nem mért” nem súlyosbít.
- Kísérő mezők (nem szűrők): `risk_reason` számokkal; `concentrated` = többeszközös protokollnál egyetlen eszköz adja
  a kiáramlás ≥ 70%-át; pozitív napok a 7-ből; ±2%-os árhatású kapacitás.
- Bizonyítás: hatékonysági állítás csak saját élő időszak után (legalább 60 nap ÉS szintenként legalább 20 jelzés).
  Tükrözött próba: a jelzett tokenek 7/14/28 napos relatív hozama az index ALATT marad-e jobban, mint 2 000 véletlen
  kiválasztásé; az A/B/C küszöbök a jelével azonosak (fordított iránnyal). Múltbeli próba csak „múltbeli teszt”
  címkével, az élő eredménysorral nem vonható össze. C ítélet esetén tájékoztató adat marad.
- Az r1 a jel (2.2.0) kiválasztását és szintjeit NEM módosítja.

### Közzététel
- Csak a minőségkapun (ok / warn) átment adat kerül közzé; fail esetén a tegnapi adat marad.
- Független forráson megerősített rendkívüli mozgás warn szinten, `extraordinary_move` jelzéssel közölhető.

### Adattermék: napi referencia-ár (p1, külön kimenet, 2026-12-08-tól)
- Eszközönként a „Mérés” szerinti ár a napi rögzített blokkon, a közzétett prices_latest.csv fájlban (a napi lenyomat
  része). Piaci poolból mért árnál a ±2%-os mélység és a likviditási besorolás is; a többi eszköznél piaci mélység
  nélkül: vault- vagy protokoll-ráta × az alapeszköz mért ára, a protokoll által rögzített ár, vagy egy 1:1 azonos
  eszköz ára. A módszer minden sorban szerepel.
- Nem élő árfolyam: minden sor megnevezi a blokkot és azt az időpontot, amikor a napi gyűjtés a blokkot olvasta
  (read_at_utc); az időátlag ablaka soronként szerepel.
- A napi árazás minden eszköze kimegy. Amelyiknek aznap nincs megbízható ára, az „nem mért” sor okkal (túl vékony
  likviditás / a poolok ára nem egyezik / hálózati hiba / mérési hiba / szigorú szabály), soha nem becslés.
- Minden sorra a figyelt tokenek szigorú szabálya: „nem mért” a sor, ha a felhasznált poolok ára 8%-nál jobban
  szór, vagy az előző nap mért árához képest a napi mozgás meghaladja a 35%-ot (ha előző nap nem volt mért ár, nincs
  összevetés). A küszöbök a minőségkapu hiba-küszöbei (quality_rules: DISPERSION_FAIL_PCT, PRICE_JUMP_FAIL_PCT); a
  kapu a figyelt tokeneknél ugyanitt áll meg.
- Az ár USDC-ben értendő: az USDC ára definíció szerint 1 (a dollárhoz kötöttsége nem mért).
- A p1 a jel számítását, kiválasztását, szintjeit és eredménysorát NEM érinti. Hatásossági állítás nem tartozik
  hozzá; a helyessége a napi lenyomattal és a láncról ellenőrizhető.
- Ha a p1 egy napon nem állítható elő hibátlanul, aznap nem kerül közzé (a jel ettől közzétehető).

### Adattermék: napi hitelráták (p2, külön kimenet, 2026-12-11-tól)
- Aave v3 (Ethereum Core piac), SparkLend és Compound v3 (USDC és WETH piac) piaconként, a napi rögzített blokkon
  (rates_latest.csv, a napi lenyomat része): a
  betéti ráta és a változó hitelráta egyszerű éves rátaként (nem kamatos, jutalmak nélkül), a protokoll saját
  függvényeiből; 6 értékes jegy.
- Aave v3 / SparkLend: a ráták és az állapotjelek (befagyasztva, szüneteltetve, hitelezés) a piac config-szavából és
  tartalék-adatából; minden nap minden piacon összevetve a protokoll saját olvasójával (PoolDataProvider, címe a
  protokoll saját címjegyzékéből). Ha egy protokoll bármely piaca eltér, vagy az összevetés nem végezhető el, aznap a
  protokoll rátái (ráta-eltérésnél) vagy állapotjelei (állapot-eltérésnél) „nem mért”.
- Compound v3: a piac saját rátafüggvényei a mai kihasználtságon, minden nap összevetve a piac görbe-paramétereiből és
  tárolt összegeiből újraszámolt értékkel; a szüneteltetés a piac saját lekérdezőiből, összevetve a szüneteltetés-bitekkel.
  Ha bármely piac eltér, vagy az összevetés nem végezhető el, aznap a protokoll rátái, illetve állapotjelei „nem mértek”;
  befagyasztás és hitelezés-kapcsoló nincs (n/a).
- „Nem mért” a sor (okkal): olvasási hiba, 1 000% fölötti ráta, Aave / Spark-nál betéti > hitelráta, nem aktív piac,
  valamint egy napig a tegnap még listázott, ma eltűnt piac. Ha egy protokoll ma nem olvasható, a tegnap ismert piacai
  okkal jelennek meg. A 0 mért nulla.
- A p2 a jel számítását, kiválasztását, szintjeit és eredménysorát NEM érinti. Hatásossági állítás nem tartozik hozzá.
- Ha a p2 egy napon nem állítható elő hibátlanul, aznap nem kerül közzé (a jel ettől közzétehető).

### Adattermék: napi változás-lista (p3, külön kimenet, 2026-12-12-től)
- Mi változott a legfrissebb közzétett adatnap és az előző KÖZZÉTETT adatnap között (changes_latest.csv, a napi
  lenyomat része). Ha egy nap nem került közzé, az előző közzétett nap régebbi; ezt egy data_gap sor mondja ki.
- Csak állapotváltás, fajtánként rögzített szótárból, mért érték (ár, ráta, mélység) nélkül: a p1 ár mért / nem mért
  vagy a „nem mért” oka változott, vagy az eszköz megjelent / eltűnt; a p1 likviditási besorolás (csak ha mindkét nap
  mért, és az árazási módszer azonos, vagy a besorolás mindkét nap mért ±2%-os pool-mélységen alapul – ráta- vagy
  definíció-alapú árra váltás nem likviditás-változás); a p2 piac rátái mért / nem mért vagy a „nem mért” oka
  változott, vagy a piac megjelent / eltűnt; a p2 piac befagyasztva / szüneteltetve / hitelezés (csak ha az állapotjel
  mindkét nap igazolt); token bekerült / kikerült a napi jel token-listájából (= a /v1/signal/{TOKEN} útvonalak);
  protokoll bekerült / kikerült a mért protokollok listájából; a minőségkapu ok / warn; a módszertani fájl lenyomata
  változott.
- A jel alapanyaga (szint, kockázati jelzés, rendkívüli mozgás) NEM része.
- Az előző nap fájljai a lenyomatát tartalmazó commitból, minden fájl bájtra egyezik a lenyomattal; ha az előző napnak
  több változata van, az utolsó (a kiszolgált), és a „compared” sorok megnevezik a lenyomatát. Ha ez nem igazolható,
  aznap nincs változás-lista (soha nem üres lista helyette). Fajtánként egy „compared” sor mondja ki, összevethető
  volt-e; nem összevetett fajtából nincs sor.
- A tárgy azonosítója a cím (eszköz, illetve piac + eszköz); a szimbólum csak címke.
- A p3 a jel számítását, kiválasztását, szintjeit és eredménysorát NEM érinti. Hatásossági állítás nem tartozik hozzá.
- Ha a p3 egy napon nem állítható elő hibátlanul, aznap nem kerül közzé (a jel ettől közzétehető).

## A visszamérés (bizonyítás) szabálya

Rögzítve 2026-10-19-én, a visszatöltött adat eredményének meglátása ELŐTT (a kód: collector/backtest.py).
- 12 hónap: az első 8 a tanuló, az utolsó 4 a vizsga-szakasz; paramétert nem hangolunk.
- Minden napra a jelet az élő kód számolja, csak az addig ismert adatból. Távok: 7, 14 (fő) és 28 nap.
- Árak (2.1.0): a teljes időszakra egységesen a jelenlegi szabályokkal újraszámolva, külön fájlban
  (data/reprice/prices.csv, a napot az aznapi mérési blokkon); az élőben gyűjtött, időbélyegzett
  data/prices.csv nem változik.
- Kiesett jelek (2.1.0): ha a jelzett napon volt ár, de a táv végén nincs, a megfigyelés kimarad (nem
  becsülünk), de szintenként és távonként kiírjuk a számukat „X / Y” formában, a leggyakoribb tokenekkel.
- Mérce: relatív hozam (a token mínusz a saját altcoin-index) és abszolút hozam (a készpénz = 0); a véletlen
  kiválasztás = az aznap mérhető összes jel-token átlaga.
- **Placebó-próba:** a vizsga-szakaszban a jelet 2000 „bekötött szemű” kiválasztással mérjük össze (minden
  jelzett napon ugyanannyi véletlenül választott token). Négy szintet mérünk, ezért a fő (14 napos) távon a jelnek
  a 2000-ből legalább 1976-ot kell megvernie (legfeljebb 24 véletlen kiválasztás érheti el vagy múlhatja felül;
  1,25%), a 7 és 28 napos távon legalább 1901-et (95%). Számítás: p = (az elérő/felülmúló véletlenek száma + 1) /
  2001; a küszöb p < 1,25%, illetve p < 5%.
- **(A) működik:** minden távon az átlagos relatív hozam > 0 és > a véletlené, a hónapok többségében is; a
  jel a fő távon a 2000 véletlen kiválasztásból legalább 1976-ot, a 7 és 28 napos távon legalább 1901-et megver; és a teljes 12 hónapon mindkét piaci szakaszban (index a 60
  napos átlaga felett / alatt) a relatív hozam >= 0; legalább 20 megfigyelés.
- **(B) részben:** legalább egy távon teljesül a feltétel, és ott a jel a 2000-ből legalább 1976-ot megver. Szűkebb állítás; eladni csak
  az élő eredménysor megerősítése után.
- **(C):** egyébként. A C azt jelenti: ennyi adatból nem különböztethető meg a szerencsétől – NEM azt, hogy a
  jel biztosan értéktelen (4 hónap kevés egy kisebb előny kimutatásához); az élő eredménysor tovább mér.
- A szabály próbája szintetikus adaton (tests/test_backtest.py): egy pénzfeldobással választó, semmit nem tudó
  jel 200 próbából 0%-ban kapott A-t és 1,5–5%-ban B-t (a régi, szigorítás előtti szabállyal 39–52% B).

## Az élő eredménysor ítélete (2.3.1-től)

Rögzítve 2026-11-05-én, az első élő ítélet kiszámítása ELŐTT (a kód: collector/track_record.py).
- Az élő eredménysor: minden napra a jel úgy, ahogy aznap közzétettük (csak a napi lenyomattal bájtra egyező,
  Bitcoin-időbélyegzett fájl), a kimenetel az élőben mért árakból (data/prices.csv) és a saját altcoin-indexből
  (data/altindex.csv). Utólag újraszámolt jel vagy ár nem számít bele.
- Csak az aktuális fő verzió napjai számítanak (ma a 2.x, 2026-10-18-tól); az alverziók és javítások napjai
  összeadódnak (a jel jelentése azonos), egy korábbi fő verzió napjai nem.
- Az egész élő időszak a vizsga-szakasz (nincs tanuló rész). A próbák és a küszöbök a visszamérésével azonosak:
  távonként legalább 20 megfigyelés, az átlagos relatív hozam > 0 és > a véletlené, a hónapok többségében is;
  placebó-próba 2000 véletlen kiválasztással (a fő, 14 napos távon legalább 1976, a 7 és 28 napos távon legalább
  1901 megvert); az (A)-hoz mindkét piaci szakaszban a relatív hozam >= 0 a teljes élő időszakon. (A), (B), (C)
  jelentése ugyanaz.
- Ítélet csak legalább 60 élő nap után (közzétett, bájtra egyező napok az aktuális fő verzióban); addig „még nem
  értékelhető”, csak leíró számokkal.
- Naponta újraszámoljuk a teljes élő időszakra, ezért az ítélet változhat (B-ből C is lehet); mindig az aktuális
  ítéletet tesszük közzé (/performance és a válaszok `track_record` blokkja).
- Az áremelés bizonyíték-feltétele („B vagy A ítélet az ÉLŐ eredménysoron”) erre az ítéletre vonatkozik.

## Változásnapló

| Verzió | Rögzítve | Hatályos | Változás |
| --- | --- | --- | --- |
| p3 | 2026-12-11 | 2026-12-12 | Új adattermék (külön kimenet, a jel verziója 2.4.2 marad): napi változás-lista (changes_latest.csv); szabályai az „Adattermék: napi változás-lista” szakaszban. |
| p2 | 2026-12-10 | 2026-12-11 | Új adattermék (külön kimenet, a jel verziója 2.4.2 marad): napi hitelráták piaconként (rates_latest.csv); szabályai az „Adattermék: napi hitelráták” szakaszban. |
| p1 | 2026-12-07 | 2026-12-08 | Új adattermék (külön kimenet, a jel verziója 2.4.2 marad): napi referencia-ár likviditással (prices_latest.csv); szabályai az „Adattermék: napi referencia-ár” szakaszban. |
| 2.4.2 | 2026-11-15 | 2026-11-16 | Javítás (a kód a rögzített szöveghez igazítva; a mérés szabályai, a jel jelentése, a küszöbök és a szintek azonosak; a 2.4.0-val és a 2.4.1-gyel együtt lép hatályba): hálózati (RPC) hiba nem változtatja meg a mérést (lásd a „2.4.2-től kimondva” bekezdést). A régi kód, ha egy lekérdezésre minden végpont hibát adott, nem állt meg, hanem kevesebb poolból vagy mintából, a kvóta nélkül, vagy tartalék módszerrel (Curve, vault, ráta) adott árat – a végponttól függő, utólag nem újraszámolható árat; ez ellentmondott a tartalék ár szabályának („csak ha a tokennek a szűrők után nincs piaci poolja”) és a mintavétel újraszámolhatóságának. Felfedezés: a 2.4.0 visszamérésének első szakasza (123 nap, nagy párhuzamos terhelés) 2 449 token-napon adott a 2.3.4-től eltérő árat (pl. 2025-10-27: a USDT mérése elbukott, a WETH a USDT-poolok nélkül, 10 helyett 5 poolból kapott árat, 4 200,9 helyett 4 170,8 $); az a szakasz törölve, a visszamérés újra fut. Nyíltan: az élő, közzétett adatban (43 nap) és a korábbi visszamérésekben 0 kvóta-hiba és 0 hálózati hibasor volt; a mintavétel csendes kiesése az adatban nyomot nem hagy – a javított újraárazás mind a 386 napot összeveti a 2.3.4 áraival. A javított kód a láncon 12 napon (terhelés alatt is) bájtra a 2.3.4 árait adta; terhelés alatt 0 csendesen eltérő nap (a hálózati hibás nap hangosan újramérendő). Végpontok (2026-11-15-i mérés): a flashbots kikerült (eth_call-ra mindenhol 403); a visszatöltés a nyilvános archív végponttal kezd, a saját végpont csak tartalék, a havi keret biztonságos maradékáig. Terv, hibamódok (K1–K15), láncon mért diagnosztika: terv/rpc-kieses-terv.md. |
| 2.4.1 | 2026-11-15 | 2026-11-16 | Javítás (a jel jelentése, az ár, a küszöbök és a szintek szabálya azonos; a 2.4.0-val együtt lép hatályba): (B12) a küszöbökkel a közzétett, két tizedesre kerekített értéket vetjük össze – eddig a kerekítés előtti lebegőpontos érték döntött, ezért egy „5.00”-ként közzétett rés lebegőpontos maradék miatt (pl. 8,04 − 3,04 = 4,999…) nem adott jelet, a közzétett szám ellentmondott a flagged mezőnek; ugyanígy az r1-nél (−2%, −5 pp). (B13) a `concentrated` kísérőmező a szöveg szerint a KIÁRAMLÁS koncentrációját méri (a legnagyobb kiáramló eszköz része a kiáramlásból); eddig a teljes – be- és kiáramló – mozgás arányát nézte (a 2.3.4 visszamérés 324 r1-sorából 18-nál változik, mind 0 -> 1; a jel és az r1-szint nem változik). (A5) a szöveg pontosítása a kód szerint (a számok nem változnak): a v4-pool díja legfeljebb 1%; a kvóták ára v4 és mintavétel nélkül; a mintablokk-sorsolás pontos képlete; a Curve-orákulum csak kétérmés pool, mélysége a kisebbik oldal 10%-a. (B15) a kód a 2.3.0 szabályához igazítva: nyilvántartott tartói út nélkül a talált 0 „nem mért” – a MORPHO tartói értéke eddig „0” volt („nincs díjfogadó”), mostantól „nem mért”, az indokban a láncon igazolt tény marad (a díjkapcsoló ki van kapcsolva); a szint nem változik. Nyíltan: a korábban közzétett napokon „0” szerepel (a lenyomatolt fájlok változatlanok). |
| 2.4.0 | 2026-11-15 | 2026-11-16 | Alverzió (a lefedettség bővül; a jel jelentése, az ár, a küszöbök és a szintek szabálya azonos): kiegészítő mélység – a token ±2%-os mélységébe (és így a likviditási besorolásába és a közölt kapacitásba) beszámítanak a két listás, saját poolokból árazott, nem kvóta token közötti poolok is (pl. stabil–stabil, BTC–BTC, ETH–ETH, két protokolltoken), amelyeket a token ára nem használt. A pool mindkét tokennek a kisebbik irányt adja, mindkét oldalt a saját aznapi árán: egy token sem kap többet a saját oldalánál, és a két tokennek adott rész összege legfeljebb a pool ±2%-os értéke (minőségkapu-őr). Az ár, az ár 1 000 $-os minimuma és a kereszt-kvóta jogosultsága változatlan. A felhasználó döntése (2026-11-15): az „óvatos változat” – a 2026-11-08-i tervezet (a pool csak a saját oldalát adja, a másik oldal bármi lehet) helyett, mert a listán kívüli párok felderítése új nyilvántartást kívánna, és az egyoldalú likviditás felfújná a mélységet. A prices.csv új oszlopai: depth_price_usd (a 2.4.0 előtti depth_usd), depth_extra_usd, extra_pools. Nyíltan: a korábban közzétett napok mélysége és besorolása nem változik (a lenyomatolt fájlok változatlanok); a visszamérés („múltbeli teszt”) a 2.4.0 szabályával külön mappában (reprice-2.4.0). |
| 2.3.4 | 2026-11-12 | 2026-11-13 | Javítás (a 2026-11-08-i kódátnézés T6 tétele; a jel jelentése, a küszöbök és a szintek szabálya azonos): a kincstárból egy igazolt tartói jutalom-elosztóba menő token nem hígulás, legfeljebb a 12 hónapban kívülről a kincstárba érkezett mennyiségig, és csak ha az elosztó a nyilvántartott jutalom-szerződésbe továbbít (data/holder_reward_distributors.csv; első bejegyzés: SKY REWARDS_DIST_LSSKY_SKY -> REWARDS_LSSKY_SKY, a Sky CHAINLOG-jából, láncon igazolva). A régi számítás a visszavásárolt, majd a stakereknek kiosztott SKY-t kétszer vette figyelembe (tartói értékként és hígulásként): 2026-11-12-én 30 783 294 SKY / 30 nap. Nyíltan: a 2.3.3-ig közzétett napok lenyomatolt fájljai nem változnak (a SKY nettója ott szigorúbb), az élő eredménysor a közzétett változatot számolja; a fő verzió nem változik. Utána a fundamentumok újraszámolása és új visszamérés („múltbeli teszt”). |
| 2.3.3 | 2026-11-09 | 2026-11-10 | Javítás (a kód a rögzített szöveghez igazítva, a jel jelentése, a küszöbök és a szintek szabálya azonos; a 2026-11-08-i kódátnézés T1–T5 tétele): (T1) egy pool egy tokennél egyszer számít – a régi kód a 2. körben egy poolt közvetlen és kereszt-kvótaként is beszámíthatott; (T2) piaci ELTÉRÉS esetén nincs tartalék ár – a régi kód ezt a védelmet soha nem kapcsolta be, mert a hibaszöveg elején a kivétel neve állt; (T3) az útkereső minden mennyiségi jelöltet megvizsgál (legfeljebb 60-at, forrásonként 20 000 átutalásig), a csonka vizsgálat „nem mért” – a régi kód csak a mennyiség szerinti első 6 vevőt vizsgálta, és ebből „igazolt 0”-t adhatott (AAVE nov. 5., 7., 8.: 6 jelölt, mind kereskedő); (T4) szintet és r1-et csak jogosult (piaci árú, nem gyenge likviditású) token kap, a véletlen kiválasztás is ebből a körből – a régi kód a gyenge likviditású SPK-nak is adott szintet (nov. 2–4.: 1, nov. 5.: 2); (T5) UNI: csak a díjkapcsoló égetése tartói érték (mainnet-Firepit + kanonikus híd a nyilvántartott L2-releaserrel), a más úton égetett UNI `other_burn_30d` – a régi kód a dead-egyenleg teljes növekedését számolta (nov. 9-én: 1 114 000 UNI / 30 nap, ebből igazolt 1 040 000, Wormhole-úton 74 000, idegen 0). Nyíltan: a 2.3.2-ig közzétett, ezekkel érintett napok (SPK szintje nov. 2–5.; az AAVE „igazolt 0” napjai; a UNI-égetés) lenyomatolt fájljai nem változnak, az élő eredménysor a közzétett (első) változatot számolja; a fő verzió nem változik (az élő eredménysor számlálása folytatódik). Utána újraárazás és új visszamérés („múltbeli teszt”). |
| 2.3.2 | 2026-11-06 | 2026-11-07 | Javítás: ha az útkereső aznap nem futott le, a néma tartói út „nem mért (az útkereső ma nem futott)”, nem igazolt 0 (eddig a hiányzó útkereső-adatot a kód „nincs kapcsolt jelölt”-nek vette). Nyíltan: 2026-11-06-án az útkereső a napi futásban átmeneti hiba miatt nem futott, és az AAVE szünetelő útja „igazolt 0”-ként jelent meg; ugyanaznap 07:35 UTC-kor újrafuttatva az útkereső 0 kapcsolt jelöltet talált, így a közzétett 0 utólag helyesnek bizonyult. A közzétett fájl nem változik. A visszatöltött napokon (útkereső-adat nélkül) a 2.3.0 dokumentált korlátja marad. |
| 2.3.1 | 2026-11-05 | 2026-11-06 | Kiegészítés: az élő eredménysor ítéletének szabálya rögzítve, az első élő ítélet előtt – a visszamérésével azonos próbák és küszöbök, az egész élő időszak a vizsga-szakasz, csak az aktuális fő verzió napjai, legalább 60 élő nap, naponta újraszámolva. A jel számítása nem változik. |
| 2.3.0 | 2026-11-04 | 2026-11-05 | Alverzió (a lefedettség bővül, a szintek szabálya azonos): a tartói érték a nyilvántartott, igazolt utakból (data/holder_paths.csv) – első érkezés a protokoll címére, kettős számolás nélkül; elhallgatott út + kapcsolt jelölt = nem mért (lehetséges költözés); szünetelő, igazolt út = igazolt 0; kiosztott token = nem mért. A hígulásnál az igazoltan protokoll-irányítású tároló a kincstár része (data/protocol_vaults.csv; ma üres). Utána teljes újraárazás és új visszamérés („múltbeli teszt”). Korlát: a visszatöltött napokra a 2026-11-04-i nyilvántartás érvényes, és régi kapcsolt-jelölt adat nincs; ezt a visszamérés kiírja. |
| 2.2.0 | 2026-11-02 | 2026-11-03 | (a kockázati jelzés sorszáma: r1, ugyanettől a naptól) Alverzió (a lefedettség bővül, a jel jelentése azonos): Aero CL-poolok (gyár-nyilvántartás, beépített időátlag) és ShibaSwap (v2-gyár); az orákulum-alapú AMM-ek kimondva a korlát-listában. A verziózási szabály kiegészül: különálló kimenet saját sorszámot kap (r1); új kimenet: kiáramlás–ár rés kockázati jelzés (r1, R2/R1), saját eredménysorral. Az áremelés feltétele kiegészül a kereslettel (100 visszatérő fizető cím, pontos definícióval) – a feltételek csak megengedik az emelést. Utána teljes újraárazás és új visszamérés („múltbeli teszt”); a 2.1.0 visszamérése változatlanul közzétéve marad. |
| 2.1.0 | 2026-10-20 | 2026-10-21 | Alverzió (a lefedettség bővül, a jel jelentése azonos): Uniswap v4 hook nélküli poolok (Initialize-eseményekből vezetett nyilvántartás); mintavételes időátlag (48, a blokk-hash-ből sorsolt blokk mediánja) a beépített időátlag nélküli vagy rövid előzményű poolokra; kereszt-kvóta (az 1. körben erős/közepes tokenek, egy lépcső); wstETH protokoll-ráta. A visszamérés egységesen újraárazott árakon fut (data/reprice/prices.csv) és kiírja a kiesett jelek számát. Az élő, időbélyegzett data/prices.csv nem változik. |
| 2.0.1 | 2026-10-19 | 2026-10-19 | Kiegészítés: a visszamérés szabálya (placebó-próbával) rögzítve az eredmény meglátása előtt. A jel számítása nem változik. |
| 2.0.0 | 2026-10-17 | 2026-10-18 | Fő verzió (a szintek szabálya változik): három szint – 3 erős (nettó > 0), 2 jelölt (bruttó > 0, nettó ≤ 0 vagy nem mért), 1 figyelendő; indok minden jel mellett; a visszamérés szintenként külön. Az 1.1.0 mérési szabályait változatlanul tartalmazza; az 1.1.0-nak nem volt élő napja (ugyanattól a naptól lépett volna hatályba). A visszatöltés és a nov. 2-i backtest a 2.0.0-t méri. |
| 1.1.0 | 2026-10-17 | 2026-10-18 | Alverzió (a lefedettség bővül): a hígulásba bekerül a kincstári/vesting kiáramlás (12 hónap, láncon igazolt címek: Uniswap Timelock, Sky MCD_PAUSE_PROXY, Lido Agent); kincstár-lista nélkül a nettó tartói érték nem mért. Új figyelt út: ether.fi visszavásárló tárca. A tartói érték összetevőinek hibája figyelmeztetés. A visszatöltés és a nov. 2-i backtest ezt a verziót méri (az 1.0.x-nek nem volt élő eredménysora). |
| 1.0.1 | 2026-10-16 | 2026-10-17 | Javítás: a végrehajtói ár-ellenőrzés párosított ügyletekből, 60 napos visszatekintéssel (a fizetés napokkal követi az átvételt; okt. 16-án egy kicsúszott kifizetés hamis -53%-ot adott). Sikertelen ellenőrzés = nem mért + figyelmeztetés, nem a teljes közzététel leállása. Múltbeli közzétett érték nem változik. |
| 1.0.0 | 2026-10-16 | 2026-10-16 | Első rögzített változat. A nov. 2-i backtest ezt a verziót méri. |
