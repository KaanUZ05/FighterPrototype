# FighterPrototype sanat rehberi

**Revizyon 02 · Kırık Eşik ana kadro olarak onaylandı · T038 / T039**

## Görsel yön

İki yetişkin dövüşçü, karanlık ve hafif fantastik bir dünyada çıplak elle savaşır. Kumaş, deri ve az sayıdaki sert parça fiziksel olarak inandırıcı kalır. Fantastik etki, avuç, önkol veya zeminde kısa süre görülen bir kuvvet izi olarak belirir. Açık yüzler, gard duruşları ve farklı giysi kesimleri iki karakteri ayırır. Yüz, el ve ayak hareketleri maç kamerasından okunur.

| Kullanım | Renk | Malzeme ve uygulama |
|---|---|---|
| Dövüş alanının orta planı | Koyu arduvaz `#293239`, taş grisi `#5C666B` | Mat bazalt ve boyalı çelik. Figürlerin arkasında geniş, düşük detaylı yüzeyler. |
| Zemin ve derinlik | Taş `#B9B4A5`, kömür `#181D20` | Ayak teması açık bir zemin çizgisi önünde seçilir. |
| Ortak kostüm malzemeleri | Grafit `#24282B`, kireç `#D0C4AA` | Dokuma kumaş, esnek sargı, mat seramik ve deri. Eklem bölgelerinde esnek kumaş. |
| Kırık Eşik | Demir kırmızısı, koyu petrol yeşili, az miktarda kehribar | Kırık seramik parçalar ve gergin sargılar A'yı, dikey katlar ve çentikli parçalar B'yi tanımlar. |
| Yankı Nöbeti | Mürdüm, duman grisi, taş beji ve çivit | A'da kısa asimetrik omuz katı, B'de diyagonal bağlar ve kısa pirinç bileklikler. |

Nötr bir üst-ön ana ışık yüzleri ve eklemleri açar. İki yana eşit dağılan yumuşak kenar ışığı dövüşçüleri arka plandan ayırır. Sis arka planda kalır. Arena yerleşimi, sahne dekoru ve çevre ışığı T046 incelemesine girer.

## Kadro alternatifleri

| İkili | Fighter A | Fighter B |
|---|---|---|
| **Kırık Eşik** | **Eşik Kıran** · Kırmızı kuşak, tek seramik omuz, geniş gard. Lunge Strike ve Arc Pulse, eklemlerdeki sıkışmış basıncın kısa toz izi halinde açılmasıyla okunur. | **Mühür Bekçisi** · Dik yaka, dar gövde, katlı koyu yeşil ceket. Energy Bolt küçük kehribar bir parça, Delayed Sigil zeminde çentikli bir sınır olarak görünür. |
| **Yankı Nöbeti** | **Yankı Dövüşçüsü** · Mürdüm kapitone, tek omuz katı, alçak gard. Darbe enerjisi kısa titreşim halkaları şeklinde önkollardan çıkar. | **Serap Muhafızı** · Taş beji tunik, çivit iç kat ve pirinç bilek halkaları. Havayı büken küçük bir prizma ve zemindeki kırılan hat iki özel hareketi ayırır. |

Kullanıcı ilk oynanabilir kadro için Kırık Eşik ikilisini, Eşik Kıran ve Mühür Bekçisi’ni seçti. Yankı Dövüşçüsü ile Serap Muhafızı, ileride eklenmek üzere konsept arşivinde duruyor. [Seçilen Kırık Eşik kadrosu](../art/concepts/Roster/Kirik_Esik_R02.png) · [Arşivlenen Yankı Nöbeti kadrosu](../art/concepts/Roster/Yanki_Nobeti_R02.png)

Dört özel hareketin mekanik rolleri onaylı. Eşik Kıran’ın ön, sol yan ve arka üretim referansı, Kırık Eşik’te seçilen kostümü ve sol omuzdaki seramik katmanları korur. Mühür Bekçisi’nin paftası dik yakayı, örgüyü ve zeytin patinalı tokaları aynı poz ve ölçek kılavuzuyla gösterir. [Eşik Kıran R03](../art/concepts/FighterA/FighterA_EsikKiran_Turnaround_R03.png) · [Mühür Bekçisi R03](../art/concepts/FighterB/FighterB_MuhurBekcisi_Turnaround_R03.png)

## Oran ve turnaround standardı

- Ortak çizim kılavuzu tabandan baş tepesine 180 cm ve yaklaşık 7,5 baş yüksekliği hedefler. Taban, diz, kalça, omuz, dirsek, bilek ve göz çizgileri iki paftada aynı ölçekte hizalanır. Yüz, saç ve giysi konturları bu ortak kılavuz içinde çeşitlenir.
- Ön, tam yan ve arka tam boy ortografik görünümler aynı ayak çizgisini, nötr A pozunu, kostümü ve renk yerleşimini kullanır. Alın, çene, el ve botlar kadraja sığar. Aynalama yapılırsa asimetrik parçaların gerçek sağ ve solu etiketlenir.
- Tam boy üç görünüşe bir üç çeyrek görünüm, yüz detayı, avuç ve bot tabanı, malzeme örnekleri ve eklem boşluğu notları eklenir. Sert parçalar dirsek ve diz kıvrımından, kalça yanından ve koltuk altından uzak tutulur. Panellerin oturma ve çömelme yönü yan görünüşte işaretlenir.
- Mesh kaynak dosyasında taban zeminde, X ileri, Y derinlik, Z yukarı. UE önizlemesinde ayak tabanı oyun zeminine oturur. Önden, yandan ve üç çeyrek açıdan ölçek, silüet, malzeme ve omuz, dirsek, kalça, diz çevresi denetlenir.
- Her iki görsel model `DA_SharedFighterStats` ve `DA_SharedNormalMoves` üzerinden aynı oyun değerlerini kullanır. 38 cm yarıçap ve 90 cm ayakta kapsül yarı yüksekliği mevcut ortak veri varlığından gelir. Kostüm, iskelet ve mesh normal hasarı, menzili, hareketi, çarpışmayı veya 60 Hz vuruş zamanını belirlemez.

## HUD ve maç okunabilirliği

- Üstte iki eş ağırlıklı can alanı, merkezde süre ve hemen altında raund skoru. Oyuncu adı veya P1/P2 etiketi tarafı gösterir. Küçük, mat yüzeyler ve ince çizgiler önceliği maç bilgisine verir.
- Mevcut özel hareket bekleme bilgisi can alanının altında ikincil boyutta kalır. Gard, isabet ve kombo mesajı kısa metinle ayırt edilir. Raund ve maç sonucu, karakterlerin el ve ayak çizgisini kapatmayacak bir alanda belirir.
- Yazı açık kireç `#EEE9DE`, panel kömür `#1B2125`. Oyuncu vurgu renkleri seçilen ikiliye uyarlanır. P1/P2 etiketi, sabit konum ve farklı şekiller renk görmeden de ayrımı sağlar. 1280×720 ve 1920×1080 testlerinde okunabilirliği, iki arena ucunu ve alçak saldırıları kontrol et.

## Referanslar ve kaynak kaydı

- Mortal Kombat 1, dövüşçüye özgü gücün ve duruşun tek karede okunabilmesi için başvuru noktası. Kostümler, yüzler ve güç motifleri bu proje için geliştirildi. [Warner Bros. Games resmî oynanış fragmanı](https://www.youtube.com/watch?v=lBYvt1_t6Q4)
- Hayati bilgiyi kalıcı, anlık vuruş bilgisini geçici tutma ilkesi için Capcom’un dövüş arayüzü kılavuzu referans alındı. [Street Fighter 6 Fighting Ground HUD](https://game.capcom.com/manual/SF6/en/ps4/page/3/3)
- Malzeme, saç ve kostüm katmanlarının farklı figürler oluşturması için TEKKEN 8’in karakter sunumuna bakıldı. [Bandai Namco resmî dövüşçü kadrosu](https://tekken.com/fighters)

Bağlantılar inceleme içindir. Yayıncı karakterleri, kostümler, logolar, ekran görüntüleri, arayüz parçaları ve sesleri kaynak varlık olarak kullanılmaz. Üretim dosyaları proje için oluşturulur veya kullanım hakkı belgelenmiş kaynaklardan gelir. Her varlık için `data/asset_register.csv` içinde kaynak dosya, yazarlık veya araç ve sürüm, istem kaydı varsa bağlantısı, kullanım koşulları, maliyet, onay revizyonu, varsa Unreal yolu ve QA sonucu girilir. Kullanım hakkı belirsiz varlıklar üretime girmez. Ücretli üretim için ayrıca kullanıcı onayı gerekir.

## Onay

Dört mekanik özel hareket rolü, Kırık Eşik görsel yönü ve iki dövüşçünün R03 paftaları onaylı. İki R01 model Unreal’a aktarıldı. T042 yan yana model incelemesi kullanıcı değerlendirmesinde. [Eşik Kıran mesh incelemesi](../reports/TASK_041_RESULT.md) · [T042 ikili model incelemesi](../reports/TASK_042_RESULT.md)
