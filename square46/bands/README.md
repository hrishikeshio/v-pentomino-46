# The minimum number of vacancies along a side of length 46

**Hrishikesh Huilgolkar**

Consider the cells \(0\le x<46,\ 0\le y<h\). Tiles must stay inside the two vertical sides and above the edge \(y=0\). They may extend across the edge \(y=h\), where their protruding cells must also be disjoint. Under these conditions the minimum vacancy count is **four at depths 9–19, five at depths 20–26, and six at depth 27**.

The depth-19 placement leaves the cells \((0,0),(0,2),(45,3),(42,2)\) vacant. The depth-23 placement leaves these same four cells and \((27,15)\) vacant. Restricting a packing to a shallower band means keeping the tiles that meet it, so the minimum vacancy count is a nondecreasing function of depth. [Depth-19 placements](width46-depth19.txt) · [Depth-23 placements](width46-depth23.txt)

The depth-26 placement has five vacancies. They are \((0,3),(3,2),(32,11),(45,0),(45,2)\). A depth-27 placement has these five vacancies and \((30,19)\). [Depth-26 placements](width46-depth26.txt) · [Depth-27 placements](width46-depth27.txt)

Each end of the band contains a closed-outer 9-by-9 corner that requires two holes. At depth 20 the two ends also contain 15-by-15 corners. If the band had just four holes, each such corner would have exactly two. With coordinates measured inward from its corner the only possibilities are \(A=\{(0,0),(0,2)\}\), \(B=\{(0,3),(3,2)\}\) and their transposes. The checker enumerates the two corner sizes from the tile definition. [Corner enumeration](../../verify.py)

The outer eight rows already exclude fourteen of the sixteen ordered pairs. The transfer starts with no occupied cells to the left. At each column, it chooses disjoint tiles anchored there that cover that column's remaining required cells and avoid its specified holes. Two masks carry the protrusions forward. An empty terminal pair enforces the opposite vertical boundary. The only surviving pairs are \((A,B)\) and \((B,A)\), interchanged by reflection. [Transfer and enumeration checks](verify.py)

For \((A,B)\), the depth-20 formula assigns one variable to each permissible physical tile. Each required band cell has a coverage clause. Every pair of tiles sharing a cell, including one beyond the open edge, has an exclusion clause. The supplied LRAT certificate derives the empty clause. Every packing of depth at least 20 therefore has at least five vacancies. [Compressed certificate](fixed-band.lrat.xz) · [Independent proof checker](../../square33-audit/VCheckRup.cs)

Suppose a depth-27 band has five vacancies. All five must already occur in the outer twenty rows. Each 23-column half has at least two, and reflecting the band lets us put a half with exactly two on the left. The left 15-by-15 corner must have both, giving four possible fixed pairs. At most three holes remain in the right half. If one lies outside its 15-by-15 corner, the remaining two must form one of the four allowed pairs in that corner. These alternatives give four finite formulas. The checker rebuilds and refutes each one using the supplied compressed proof. This excludes five vacancies at depth 27 and proves the second transition. [Depth-27 formula generator](depth27.py)

Run from this directory with Python and PowerShell. The check needs Python's standard library. Pass `-RegenerateDepth27With PATH_TO_CADICAL` to generate fresh refutations for the four depth-27 cases.

```powershell
./replay.ps1 -WorkDirectory PATH_TO_NEW_WORK_DIRECTORY
```
