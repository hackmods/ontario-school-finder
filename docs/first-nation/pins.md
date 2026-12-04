# First Nation school map pins

The method behind First Nation schools (rules, sources, refreshing, take-downs): [docs/first-nation.md](../first-nation.md).

A First Nation school gets a map pin only when two independent readers put the building within 150 m of each other (pipeline/first_nation.py, PIN_AGREE_M). Until then the page shows the community boundary (a school on a reserve) or the postal area (a school in a town), never a pin, and distances are measured from a point inside that area.

Readers used on 2026-12-03:

- **OpenStreetMap**: a feature tagged as this school (amenity=school, or a named school building), read with one Overpass query for Ontario and with Nominatim name searches. ODbL; credited on every map.
- **Natural Resources Canada geolocator**: an exact street-address answer only (qualifier POSITION or ADDRESS), never a place-name or community centre. Most schools on reserves have no civic address this service knows.
- Looked for and not found for any school: map links or coordinates published by the school, First Nation or education authority; Government of Canada or Ontario coordinates; Wikidata coordinates.

Two OpenStreetMap features are one reader, not two.

## Agreed (3)

| id | school | pin | reader 1 | reader 2 | apart |
|---|---|---|---|---|---:|
| 663670 | Batchewana Learning Centre | 46.529566, -84.27656 | [OpenStreetMap](https://www.openstreetmap.org/way/759009209): school mapped as "Batchewana Learning Centre" | Natural Resources Canada geolocator: exact address match: 15 Jean Avenue, City Of Sault Ste. Marie, Ontario | 87 m |
| F00005 | Christian Island Elementary School | 44.822362, -80.171494 | [OpenStreetMap](https://www.openstreetmap.org/way/687610825): school mapped as "Christian Island Elementary School" | Natural Resources Canada geolocator: exact address match: 119 Mkade Kegwin Miikan, Christian Island 30, Ontario | 69 m |
| F00011 | Jamieson Elementary | 43.067079, -80.119857 | [OpenStreetMap](https://www.openstreetmap.org/way/755489516): school mapped as "Jamieson Elementary School" | Natural Resources Canada geolocator: exact address match: 1613 Chiefswood Road, Six Nations 40, Ontario | 117 m |

## One reader so far (waiting for a second)

A second reader that agrees within 150 m turns any of these into a pin: the school or authority confirming the spot, a published map link, or an exact address answer.

| id | school | reader | point | note | geolocator answer |
|---|---|---|---|---|---|
| F00003 | Antler River Elementary School | [OpenStreetMap](https://www.openstreetmap.org/way/724722578) | 42.817434, -81.474554 | OSM way tagged amenity=school, name 'Antler River Elemetry School' (sic), operator Chippewas of the Thames First Nation | no exact address answer |
| F00008 | Biigtigong Nishnaabeg Endzhi-gkinoohmaading | [OpenStreetMap](https://www.openstreetmap.org/way/391487081) | 48.625220, -86.267250 | OSM way amenity=school 'Pic River Elementary School' (Pic River = Biigtigong); name differs from listed name, lower confidence | no exact address answer |
| 881912 | Bkejwanong Kinomaagewgamig | [OpenStreetMap](https://www.openstreetmap.org/way/755489521) | 42.591961, -82.496184 | OSM way amenity=school, name Walpole Island Elementary School, alt name Bkejwanong Kinomaagewgamig | no exact address answer |
| 663344 | Deer Lake First Nations (David Meekis) | [OpenStreetMap](https://www.openstreetmap.org/way/661003053) | 52.634504, -94.062076 | OSM way amenity=school, name Deer Lake First Nation School | no exact address answer |
| 667072 | Delores D. Echum Composite School | [OpenStreetMap](https://www.openstreetmap.org/way/759249812) | 51.265367, -80.597000 | OSM way amenity=school, name Delores D. Echum Composite School | no exact address answer |
| 663921 | Dennis Franklin Cromarty High School | [OpenStreetMap](https://www.openstreetmap.org/way/759671728) | 48.389122, -89.279546 | OSM way amenity=school, name Dennis Franklin Cromarty High School, operator NNEC | no exact address answer |
| 663492 | Eenchokay Birchstick School | [OpenStreetMap](https://www.openstreetmap.org/way/793511613) | 51.807024, -93.981498 | OSM way (building=school) named Eenchokay Birchstick School, Airport Road, Pikangikum (via Nominatim) | no exact address answer |
| F00007 | Emily C. General Elementary | [OpenStreetMap](https://www.openstreetmap.org/way/340656817) | 43.045867, -80.067263 | OSM way amenity=school, Emily C. General Elementary School, Six Nations of the Grand River | “1575 Onondaga Road, Six Nations 40, Ontario”, 274 m away: too far |
| 663048 | Francine J. Wesley Secondary School | [OpenStreetMap](https://www.openstreetmap.org/way/759694934) | 52.294214, -81.638244 | OSM way amenity=school, Francine J. Wesley Secondary School | no exact address answer |
| F00009 | I.L. Thomas Elementary | [OpenStreetMap](https://www.openstreetmap.org/way/340656811) | 43.056297, -80.023633 | OSM way amenity=school, I.L. Thomas Odadrihonyanita Elementary School, Six Nations | no exact address answer |
| F00010 | J.C. Hill Elementary | [OpenStreetMap](https://www.openstreetmap.org/way/392125099) | 43.068550, -80.120391 | OSM way amenity=school, JC Hill Elementary School, Six Nations | “1772 Scugog Line 4, Township Of Scugog, Ontario”, 146902 m away: too far |
| 663352 | John C Yesno Education Centre | [OpenStreetMap](https://www.openstreetmap.org/way/632274142) | 51.557973, -87.908912 | OSM way amenity=school, John C Yesno Education Centre | no exact address answer |
| 663654 | Kenjgewin Teg Secondary School | [OpenStreetMap](https://www.openstreetmap.org/node/3788216820) | 45.812214, -82.157931 | OSM node amenity=college 'Kenjgewin Teg Educational Institute' (KTEI), not tagged amenity=school; address 374A Hwy 551 is KTEI; lower confidence | no exact address answer |
| F00006 | Kikendawt Kinoomaadii Gamig (Dokis School) | [OpenStreetMap](https://www.openstreetmap.org/way/689154469) | 46.133959, -80.036702 | OSM way amenity=school, Dokis School, operator Dokis First Nation | no exact address answer |
| F00013 | Lloyd S. King Elementary School | [OpenStreetMap](https://www.openstreetmap.org/way/755489517) | 43.009931, -80.093561 | OSM way amenity=school, Lloyd S. King Elementary School, Mississauga of the Credit | no exact address answer |
| 663205 | Migisi Sahgaigan School | [OpenStreetMap](https://www.openstreetmap.org/way/759706046) | 49.736761, -93.055904 | amenity=school (found via Nominatim name search) | no exact address answer |
| 663375 | Migizi Miigwanan Secondary School | [OpenStreetMap](https://www.openstreetmap.org/way/1365405751) | 49.787764, -86.566498 | amenity=school (found via Nominatim name search) | no exact address answer |
| F00014 | Migizi Wazisin Elementary School | [OpenStreetMap](https://www.openstreetmap.org/way/1128222169) | 49.787589, -86.567629 | amenity=school (found via Nominatim name search) | no exact address answer |
| 663719 | Mizhakiiwetung Memorial School | [OpenStreetMap](https://www.openstreetmap.org/way/759707349) | 50.135702, -94.931063 | amenity=school (found via Nominatim name search) | no exact address answer |
| 663824 | Nbisiing Secondary School | [OpenStreetMap](https://www.openstreetmap.org/way/633111892) | 46.329685, -79.521027 | amenity=school (found via Nominatim name search) | no exact address answer |
| 663883 | Netamisakomik Centre for Education | [OpenStreetMap](https://www.openstreetmap.org/node/3126283128) | 48.690705, -85.641601 | amenity=school (found via Nominatim name search) | no exact address answer |
| 663405 | North Caribou Lake First Nation High School | [OpenStreetMap](https://www.openstreetmap.org/way/1352350896) | 52.954145, -91.338990 | amenity=school, named North Caribou Lake First Nation School on Whitefish Lake Road (found via Nominatim name search) | no exact address answer |
| 664875 | Peetabeck Academy | [OpenStreetMap](https://www.openstreetmap.org/way/396107747) | 52.215467, -81.687095 | amenity=school (found via Nominatim name search) | “1 Albany Street, Town Of Fort Erie, Ontario”, 1055746 m away: too far |
| F00019 | Quinte Mohawk School | [OpenStreetMap](https://www.openstreetmap.org/way/685697273) | 44.185045, -77.135875 | amenity=school, 1624 York Road (found via Nominatim name search) | no exact address answer |
| 663284 | Reverend Eleazar Winter Education Centre | [OpenStreetMap](https://www.openstreetmap.org/way/1391558689) | 53.841098, -89.550090 | tagged office=educational_institution, named Rev. Eleazar Winter Educational Centre (Wapekeka School) (found via Nominatim name search) | “1 School Road, Neyaashiinigmiing, Ontario”, 1165014 m away: too far |
| 663794 | Sakatcheway Anishinabe School | [OpenStreetMap](https://www.openstreetmap.org/way/1434450669) | 50.149938, -94.006255 | amenity=school (found via Nominatim name search) | no exact address answer |
| F00020 | Shawanosowe School | [OpenStreetMap](https://www.openstreetmap.org/way/992347079) | 46.063227, -81.779360 | amenity=school (found via Nominatim name search) | no exact address answer |
| 663263 | Vezina Secondary School | [OpenStreetMap](https://www.openstreetmap.org/way/631224787) | 52.924028, -82.428814 | amenity=school (found via Nominatim name search) | no exact address answer |
| F00023 | Waninitawingaang Memorial School | [OpenStreetMap](https://www.openstreetmap.org/way/319909897) | 50.289626, -92.307181 | amenity=school (found via Nominatim name search) | no exact address answer |
| 663662 | Wiikwemkoong High School | [OpenStreetMap](https://www.openstreetmap.org/way/649259029) | 45.811783, -81.711000 | amenity=school, named Wasse-Abin Wikwemikong High School on Henry Street (found via Nominatim name search) | no exact address answer |
| 663735 | Zhingwaako Zaaga'igan School | [OpenStreetMap](https://www.openstreetmap.org/way/759680550) | 48.377204, -92.163431 | amenity=school, named Zhingwaako Zaaga'Iganing Public School, Lac La Croix (found via Nominatim name search) | no exact address answer |
| 663030 | I.R. Churchill Elementary School | Natural Resources Canada geolocator | 48.374335, -89.267556 | exact address answer “2040 Walsh Street East, City Of Thunder Bay, Ontario” | (this is the reader) |
| 663582 | Bimose Community High School | Natural Resources Canada geolocator | 49.78393, -94.450587 | exact address answer “1450 Valley Drive, City Of Kenora, Ontario” | (this is the reader) |
| 664035 | Ohahase Education Centre | Natural Resources Canada geolocator | 44.187318, -77.124976 | exact address answer “1825 York Road, Tyendinaga Mohawk Territory, Ontario” | (this is the reader) |
| 664541 | Gaagagekiizhik Gakinoo'amaadiiwi'gamig | Natural Resources Canada geolocator | 49.78393, -94.450587 | exact address answer “1450 Valley Drive, City Of Kenora, Ontario” | (this is the reader) |
| 664570 | Neskantaga Education Centre High School | Natural Resources Canada geolocator | 44.200722, -78.050173 | exact address answer “100 School House Road, Township Of Alnwick/haldimand, Ontario” | (this is the reader) |
| 664766 | Laura McKenzie Learning Centre | Natural Resources Canada geolocator | 44.81198, -80.191311 | exact address answer “8 Epingishmok Miikan, Christian Island 30, Ontario” | (this is the reader) |
| 664813 | Six Nations Polytechnic Secondary School | Natural Resources Canada geolocator | 43.152305, -80.225665 | exact address answer “411 Elgin Street, City Of Brantford, Ontario” | (this is the reader) |
| 667528 | Mamawmatawa Holistic Education Centre | Natural Resources Canada geolocator | 51.286211, -80.619187 | exact address answer “2 Musko Avenue, Town Of Moosonee, Ontario” | (this is the reader) |
| 669812 | Kinoomaadziwin Education Body | Natural Resources Canada geolocator | 44.171687, -80.395965 | exact address answer “132 Osprey Street North, Township Of Southgate, Ontario” | (this is the reader) |
| 884686 | Seventh Fire Secondary School | Natural Resources Canada geolocator | 48.443734, -89.229815 | exact address answer “175 High Street North, City Of Thunder Bay, Ontario” | (this is the reader) |
| 888751 | Matawa Education & Care Centre | Natural Resources Canada geolocator | 48.385697, -89.270241 | exact address answer “200 Lillie Street North, City Of Thunder Bay, Ontario” | (this is the reader) |
| F00001 | Aamjiwnaang Binoojiinyag Kino Maagewgamgoons Early Learning Centre | Natural Resources Canada geolocator | 42.914906, -82.452092 | exact address answer “1900 Virgil Avenue, Sarnia 45, Ontario” | (this is the reader) |

## Placed by postal area (schools in towns with no agreed pin)

| id | school | postal code |
|---|---|---|
| 663582 | Bimose Community High School | P9N 3Y4 |
| 663921 | Dennis Franklin Cromarty High School | P7C 4P3 |
| 664541 | Gaagagekiizhik Gakinoo'amaadiiwi'gamig | P9N 3Y4 |
| 663030 | I.R. Churchill Elementary School | P7E 4W2 |
| 663930 | Keewaytinook Internet High School | P7A 4L8 |
| 888751 | Matawa Education & Care Centre | P7C 5Y2 |
| 669286 | Meno Biimadeswin Adult Education & Training Centre | P7A 5C2 |
| 663700 | Pelican Falls First Nations High School | P8T 0A7 |
| 663743 | Seven Generations Secondary School | P9A 3M6 |
| 884686 | Seventh Fire Secondary School | P7A 8C7 |
| 664813 | Six Nations Polytechnic Secondary School | N3S 7P5 |
| 665448 | Teaching Lodge School - Kaa'Naa'Matay Wiigiiam | P0X 1C0 |
| 663727 | Wahsa Distance Education Centre | P8T 1B7 |

## Not pinned on purpose

- 663930 Keewaytinook Internet High School: an OpenStreetMap feature with this name is in Red Lake, not at the Thunder Bay address the Ministry lists.
- F00002 and 663573: only same-name schools elsewhere in Ontario.
- 664570 Neskantaga: only a generic "Elementary School" feature, not the high school.
- 663727 Wahsa Distance Education Centre: only a commercial building matched.
- F00007 Emily C. General: OpenStreetMap and the geolocator are 274 m apart, over the 150 m rule.
