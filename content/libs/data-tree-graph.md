---
title: Data.Tree and Data.Graph
summary: Multi-way rose trees, and graph algorithms over adjacency-list arrays of Int vertices.
group: Containers
order: 6
module: Data.Tree, Data.Graph
package: containers
imports: import Data.Tree; import Data.Graph
links: data-list, data-array
---

`Data.Tree` provides rose trees, in which every node has a label and a list
of children. `Data.Graph` provides directed graphs whose vertices are `Int`
values and the classic depth-first algorithms on them, such as topological sort,
reachability and strongly connected components. Both modules belong to the
`containers` package, which ships with GHC.

The names in these modules do not clash with the Prelude, so they are usually
imported unqualified. `Data.Graph` re-exports [[Tree]], [[Node]] and
[[Forest]], because its search functions return forests.

```haskell
>>> t = Node 1 [Node 2 [Node 4 []], Node 3 []]
>>> flatten t
[1,2,4,3]
>>> sum t
10
>>> topSort (buildG (0, 3) [(0, 1), (1, 2), (0, 3)])
[0,1,2,3]
```

The most common entry point into `Data.Graph` is [[stronglyConnComp]],
which takes nodes with keys of any `Ord` type and the keys each node depends
on, and returns the nodes grouped into cycles in dependency order. GHC itself
uses it to order bindings and modules. The lower-level functions work on a
[[Graph]], which is an `Array` from vertices to adjacency lists, so the
functions from [[data-array:]] also apply to it.

## Trees

@type Tree
data Tree a = Node {rootLabel :: a, subForest :: [Tree a]}
alias: rootLabel, subForest

Represents a non-empty tree whose nodes have a label and any number of children.

`rootLabel` and `subForest` are record fields, so they work as accessor
functions and in record update syntax. A leaf is a node with an empty
`subForest`. There is no empty tree. Use `Maybe (Tree a)` or a [[Forest]]
when you need one.

`Tree` has instances of `Eq`, `Ord`, `Show`, `Read`, `Functor`,
`Applicative`, `Monad`, `MonadFix`, `MonadZip`, `Foldable`, `Traversable`
and `NFData`. `Foldable` visits the labels in pre-order, the same order as
[[flatten]]. `Show` prints the record syntax, which is hard to read for
anything but small trees, so use [[drawTree]] to inspect one.

```haskell
>>> t = Node 'a' [Node 'b' [], Node 'c' []]
>>> rootLabel t
'a'
>>> map rootLabel (subForest t)
"bc"
>>> Node 1 []
Node {rootLabel = 1, subForest = []}
>>> length t
3
>>> fmap succ t == Node 'b' [Node 'c' [], Node 'd' []]
True
```

see: Node, Forest, foldTree

@ctor Node
Node :: a -> [Tree a] -> Tree a

Builds a tree from a root label and a list of subtrees.

`Node` is the only constructor of [[Tree]].

```haskell
>>> flatten (Node 'r' [Node 'x' [], Node 'y' [Node 'z' []]])
"rxyz"
>>> case Node 5 [] of Node x ts -> (x, null ts)
(5,True)
```

see: Tree, unfoldTree

@type Forest
type Forest a = [Tree a]

Names a list of trees.

The synonym is used for the children of a node and for the results of graph
searches.

```haskell
>>> map rootLabel ([Node 1 [], Node 2 []] :: Forest Int)
[1,2]
```

see: Tree

## Consuming trees

@fn foldTree
foldTree :: (a -> [b] -> b) -> Tree a -> b

Folds a tree bottom-up, combining each label with the results already computed for its children.

This is the catamorphism of `Tree`, so most functions that consume a whole
tree can be written with it.

```haskell
>>> t = Node 1 [Node 2 [Node 4 []], Node 3 []]
>>> foldTree (\x xs -> x + sum xs) t
10
>>> foldTree (\_ xs -> 1 + maximum (0 : xs)) t
3
>>> foldTree (\_ xs -> if null xs then 1 else sum xs) t
2
```

The second example computes the depth and the third counts the leaves.

see: flatten, levels

@fn flatten
flatten :: Tree a -> [a]

Returns the labels of a tree in pre-order, with each node before its children.

This is the same as `toList` from the `Foldable` instance.

```haskell
>>> flatten (Node 1 [Node 2 [Node 4 []], Node 3 []])
[1,2,4,3]
>>> flatten (Node 'x' [])
"x"
```

see: levels, foldTree

@fn levels
levels :: Tree a -> [[a]]

Returns the labels of a tree grouped by depth, from the root down.

Each inner list holds the labels at one depth from left to right, so
`concat . levels` is a breadth-first traversal.

```haskell
>>> levels (Node 1 [Node 2 [Node 4 []], Node 3 []])
[[1],[2,3],[4]]
>>> levels (Node 'x' [])
["x"]
```

see: flatten

@fn drawTree
drawTree :: Tree String -> String

Renders a tree of strings as ASCII art, one label per line.

Use `fmap show` to draw a tree of other values. The result ends with a
newline, so print it with `putStr`.

```haskell
>>> putStr (drawTree (fmap show (Node 1 [Node 2 [Node 4 []], Node 3 []])))
1
|
+- 2
|  |
|  `- 4
|
`- 3
```

see: drawForest

@fn drawForest
drawForest :: [Tree String] -> String

Renders a list of trees of strings as ASCII art, with a blank line after each tree.

```haskell
>>> lines (drawForest [Node "a" [Node "b" []], Node "c" []])
["a","|","`- b","","c",""]
```

see: drawTree

## Building trees

@fn unfoldTree
unfoldTree :: (b -> (a, [b])) -> b -> Tree a

Builds a tree from a seed, using a function that returns a label and the seeds of the children.

The tree is built lazily, so the function may describe an infinite tree as
long as you only look at a finite part of it.

```haskell
>>> flatten (unfoldTree (\n -> (n, [m | m <- [2 * n, 2 * n + 1], m <= 7])) 1)
[1,2,4,5,3,6,7]
>>> rootLabel (unfoldTree (\n -> (n, [n + 1])) 0)
0
>>> take 3 (map head (levels (unfoldTree (\n -> (n, [n + 1])) 0)))
[0,1,2]
```

see: unfoldForest, unfoldTreeM, foldTree

@fn unfoldForest
unfoldForest :: (b -> (a, [b])) -> [b] -> [Tree a]

Builds a list of trees from a list of seeds with the same function as [[unfoldTree]].

`unfoldForest f` is `map (unfoldTree f)`.

```haskell
>>> map flatten (unfoldForest (\n -> (n, [n * 10 | n < 5])) [1, 7])
[[1,10],[7]]
```

see: unfoldTree

@fn unfoldTreeM
unfoldTreeM :: Monad m => (b -> m (a, [b])) -> b -> m (Tree a)
alias: unfoldForestM

Builds a tree from a seed with a monadic function, running the actions in depth-first order.

`unfoldForestM` does the same for a list of seeds. Because the actions run
in a monad, the whole tree is built before the result is returned, so the
tree must be finite.

```haskell
>>> unfoldTreeM (\n -> if n < 0 then Nothing else Just (n, [n - 1 | n > 0])) 2
Just (Node {rootLabel = 2, subForest = [Node {rootLabel = 1, subForest = [Node {rootLabel = 0, subForest = []}]}]})
>>> fmap flatten (unfoldTreeM (\n -> print n >> pure (n, [m | m <- [2 * n, 2 * n + 1], m <= 3])) 1)
1
2
3
[1,2,3]
>>> fmap (map rootLabel) (unfoldForestM (\n -> Just (n, [])) [1, 2])
Just [1,2]
```

see: unfoldTreeM_BF, unfoldTree

@fn unfoldTreeM_BF
unfoldTreeM_BF :: Monad m => (b -> m (a, [b])) -> b -> m (Tree a)
alias: unfoldForestM_BF

Builds a tree from a seed with a monadic function, running the actions in breadth-first order.

The result is the same tree as [[unfoldTreeM]] builds, and only the order of
the effects differs. `unfoldForestM_BF` does the same for a list of seeds.

```haskell
>>> f n = print n >> pure (n, [m | m <- [2 * n, 2 * n + 1], m <= 5])
>>> fmap flatten (unfoldTreeM_BF f 1)
1
2
3
4
5
[1,2,4,5,3]
>>> fmap flatten (unfoldTreeM f 1)
1
2
4
5
3
[1,2,4,5,3]
>>> fmap (map rootLabel) (unfoldForestM_BF (\n -> Just (n, [])) [1, 2])
Just [1,2]
```

see: unfoldTreeM

## Graph types

@type Graph
type Graph = Array Vertex [Vertex]
module: Data.Graph

Represents a directed graph as an array that maps each vertex to the list of vertices it has edges to.

The array bounds define the set of vertices, which is a contiguous range of
`Int`s. Build a graph with [[buildG]] or [[graphFromEdges]], or with
`listArray` from `Data.Array` if you already have adjacency lists. Because a
`Graph` is an ordinary immutable `Array`, `!` gives the successors of a
vertex.

```haskell
import Data.Array ((!))

>>> g = buildG (0, 2) [(0, 1), (0, 2), (1, 2)]
>>> g
array (0,2) [(0,[2,1]),(1,[2]),(2,[])]
>>> g ! 0
[2,1]
```

see: buildG, Vertex, Table

@type Vertex
type Vertex = Int
module: Data.Graph

Names the type of graph vertices, which are `Int` indices into the [[Graph]] array.

```haskell
>>> vertices (buildG (3, 5) []) :: [Vertex]
[3,4,5]
```

see: Graph, Edge

@type Edge
type Edge = (Vertex, Vertex)
module: Data.Graph

Names a directed edge as a pair of the source vertex and the target vertex.

```haskell
>>> edges (buildG (0, 1) [(0, 1)]) :: [Edge]
[(0,1)]
```

see: buildG, edges

@type Bounds
type Bounds = (Vertex, Vertex)
module: Data.Graph

Names the lowest and highest vertex of a graph, inclusive.

```haskell
>>> length (vertices (buildG ((1, 4) :: Bounds) []))
4
```

see: buildG

@type Table
type Table a = Array Vertex a
module: Data.Graph

Names an array indexed by vertex, used for per-vertex data such as degrees.

[[indegree]] and [[outdegree]] return a `Table Int`, and a [[Graph]] is a
`Table [Vertex]`.

```haskell
>>> outdegree (buildG (0, 1) [(0, 1)]) :: Table Int
array (0,1) [(0,1),(1,0)]
```

see: Graph

## Building graphs

@fn buildG
buildG :: Bounds -> [Edge] -> Graph
module: Data.Graph

Builds a graph from its vertex bounds and a list of edges.

Each vertex's adjacency list has its targets in reverse order of the edge
list, and duplicate edges are kept. The source of every edge must be within
the bounds, otherwise evaluating the graph throws an array index error. Edge
targets are not checked by `buildG` itself, but a target outside the bounds
makes the search functions fail later. This takes *O(V + E)* time.

```haskell
>>> buildG (0, 3) [(0, 1), (1, 2), (0, 3)]
array (0,3) [(0,[3,1]),(1,[2]),(2,[]),(3,[])]
>>> buildG (0, 1) [(0, 1), (0, 1)]
array (0,1) [(0,[1,1]),(1,[])]
>>> buildG (0, 1) [(5, 0)] == buildG (0, 1) []
*** Exception: Ix{Int}.index: Index (5) out of range ((0,1))
>>> topSort (buildG (0, 1) [(0, 5)])
*** Exception: Ix{Int}.index: Index (5) out of range ((0,1))
```

see: graphFromEdges, edges

@fn graphFromEdges
graphFromEdges :: Ord key => [(node, key, [key])] -> (Graph, Vertex -> (node, key, [key]), key -> Maybe Vertex)
module: Data.Graph

Builds a graph from nodes with keys and lists of the keys they point to, and returns the graph with two lookup functions.

Each input triple is a node payload, its key, and the keys of its
successors. The vertices are numbered from 0 in the order of the sorted keys.
The second component of the result maps a vertex back to its triple, and the
third maps a key to its vertex. Successor keys that do not belong to any
node are dropped silently. This takes *O((V + E) log V)* time.

```haskell
>>> (g, fromVertex, toVertex) = graphFromEdges [("main", 'm', "ab"), ("a", 'a', "b"), ("b", 'b', "z")]
>>> g
array (0,2) [(0,[1]),(1,[]),(2,[0,1])]
>>> fromVertex 2
("main",'m',"ab")
>>> toVertex 'a'
Just 0
>>> toVertex 'z'
Nothing
>>> map (\v -> let (n, _, _) = fromVertex v in n) (topSort g)
["main","a","b"]
```

see: graphFromEdges', stronglyConnComp

@fn graphFromEdges'
graphFromEdges' :: Ord key => [(node, key, [key])] -> (Graph, Vertex -> (node, key, [key]))
module: Data.Graph

Builds a graph like [[graphFromEdges]] but returns only the graph and the vertex-to-node function.

```haskell
>>> (g, fromVertex) = graphFromEdges' [("x", 1, [2]), ("y", 2, [])]
>>> g
array (0,1) [(0,[1]),(1,[])]
>>> fromVertex 1
("y",2,[])
```

see: graphFromEdges

@fn transposeG
transposeG :: Graph -> Graph
module: Data.Graph

Reverses the direction of every edge.

```haskell
>>> transposeG (buildG (0, 2) [(0, 1), (1, 2)])
array (0,2) [(0,[]),(1,[0]),(2,[1])]
```

see: indegree

## Querying graphs

@fn vertices
vertices :: Graph -> [Vertex]
module: Data.Graph

Returns all vertices of a graph in ascending order.

```haskell
>>> vertices (buildG (0, 3) [(0, 1)])
[0,1,2,3]
```

see: edges

@fn edges
edges :: Graph -> [Edge]
module: Data.Graph

Returns all edges of a graph, ordered by source vertex.

```haskell
>>> edges (buildG (0, 2) [(1, 2), (0, 1)])
[(0,1),(1,2)]
```

see: vertices, buildG

@fn outdegree
outdegree :: Graph -> Array Vertex Int
alias: indegree
module: Data.Graph

Returns an array with the number of edges leaving each vertex. `indegree` counts the edges arriving at each vertex.

```haskell
>>> g = buildG (0, 2) [(0, 1), (0, 2), (1, 2)]
>>> outdegree g
array (0,2) [(0,2),(1,1),(2,0)]
>>> indegree g
array (0,2) [(0,0),(1,1),(2,2)]
```

see: transposeG

## Searching

All functions in this group run a depth-first search and take
*O(V + E)* time.

@fn dfs
dfs :: Graph -> [Vertex] -> Forest Vertex
module: Data.Graph

Returns the spanning forest of a depth-first search started from each of the given vertices in turn.

A vertex already visited from an earlier root is not visited again, so the
trees are disjoint. The result is built lazily.

```haskell
>>> g = buildG (0, 4) [(0, 1), (1, 2), (3, 4)]
>>> map flatten (dfs g [3])
[[3,4]]
>>> map flatten (dfs g [1, 0])
[[1,2],[0]]
```

see: dff, reachable

@fn dff
dff :: Graph -> [Tree Vertex]
module: Data.Graph

Returns the spanning forest of a depth-first search that tries every vertex in ascending order.

`dff g` is `dfs g (vertices g)`.

```haskell
>>> map flatten (dff (buildG (0, 4) [(0, 1), (1, 2), (3, 4)]))
[[0,1,2],[3,4]]
```

see: dfs, components

@fn reachable
reachable :: Graph -> Vertex -> [Vertex]
module: Data.Graph

Returns the vertices reachable from a vertex, including the vertex itself, in depth-first pre-order.

```haskell
>>> g = buildG (0, 4) [(0, 1), (1, 2), (2, 0), (3, 4)]
>>> reachable g 0
[0,1,2]
>>> reachable g 4
[4]
```

see: path, dfs

@fn path
path :: Graph -> Vertex -> Vertex -> Bool
module: Data.Graph

Returns `True` if there is a path from the first vertex to the second.

Every vertex has a path to itself.

```haskell
>>> g = buildG (0, 3) [(0, 1), (1, 2)]
>>> path g 0 2
True
>>> path g 2 0
False
>>> path g 3 3
True
```

see: reachable

@fn topSort
topSort :: Graph -> [Vertex]
module: Data.Graph

Returns the vertices in topological order, so that every edge goes from an earlier vertex to a later one.

If the graph has cycles, the result is still a list of every vertex, but
the order cannot respect the edges inside a cycle and no error is reported.
Use [[scc]] or [[stronglyConnComp]] if you need to detect cycles.

```haskell
>>> topSort (buildG (0, 3) [(0, 1), (1, 2), (0, 3)])
[0,1,2,3]
>>> topSort (buildG (0, 2) [(2, 1), (1, 0)])
[2,1,0]
```

see: reverseTopSort, stronglyConnComp

@fn reverseTopSort
reverseTopSort :: Graph -> [Vertex]
module: Data.Graph

Returns the vertices in reverse topological order, so that every edge goes from a later vertex to an earlier one.

This is the order in which to process vertices whose edges point at their
dependencies, and it is cheaper than `reverse . topSort`.

```haskell
>>> reverseTopSort (buildG (0, 3) [(0, 1), (1, 2), (0, 3)])
[3,2,1,0]
```

see: topSort

@fn components
components :: Graph -> [Tree Vertex]
module: Data.Graph

Returns the connected components of a graph, ignoring the direction of edges.

Each component is returned as a spanning tree.

```haskell
>>> map flatten (components (buildG (0, 4) [(1, 0), (3, 4)]))
[[0,1],[2],[3,4]]
```

see: scc, dff

@fn scc
scc :: Graph -> [Tree Vertex]
module: Data.Graph

Returns the strongly connected components of a graph, each as a spanning tree, in reverse topological order.

Each component comes after the components that its edges lead to. For named
nodes with dependencies, [[stronglyConnComp]] is usually more convenient.

```haskell
>>> map flatten (scc (buildG (0, 4) [(0, 1), (1, 2), (2, 0), (3, 4)]))
[[4],[3],[0,1,2]]
```

see: stronglyConnComp, components

@fn bcc
bcc :: Graph -> [Tree [Vertex]]
module: Data.Graph

Returns the biconnected components of an undirected graph.

The graph must be undirected, which means every edge is present in both
directions. A biconnected component is a maximal set of vertices that stays
connected when any single vertex is removed. The result is a forest whose
nodes are components, and a child component shares an articulation point
with its parent.

```haskell
>>> g = buildG (0, 3) [(0, 1), (1, 0), (1, 2), (2, 1), (2, 0), (0, 2), (2, 3), (3, 2)]
>>> map flatten (bcc g)
[[[0,2,1],[2,3]]]
```

In this graph the triangle 0, 1, 2 is one component, and the edge from 2 to 3
is another. Vertex 2 is the articulation point between them.

see: components

## Strongly connected components

@type SCC
data SCC vertex = AcyclicSCC vertex | CyclicSCC [vertex]
alias: AcyclicSCC, CyclicSCC
module: Data.Graph

Represents one strongly connected component, either a single vertex outside any cycle or the vertices of a cycle.

A vertex with an edge to itself is a `CyclicSCC` with one element. `SCC`
has instances of `Eq`, `Show`, `Read`, `Functor`, `Foldable`, `Traversable`
and `NFData`.

```haskell
>>> stronglyConnComp [("a", 1, [2]), ("b", 2, [1]), ("c", 3, [1]), ("d", 4, [4])]
[CyclicSCC ["d"],CyclicSCC ["a","b"],AcyclicSCC "c"]
>>> length (CyclicSCC "xyz")
3
```

see: stronglyConnComp, flattenSCC

@fn stronglyConnComp
stronglyConnComp :: Ord key => [(node, key, [key])] -> [SCC node]
module: Data.Graph

Groups nodes into strongly connected components and returns them in reverse topological order.

The input has the same shape as for [[graphFromEdges]]: a payload, a key,
and the keys the node depends on. In the result, each component comes after
every component it depends on, so processing the list from the front handles
dependencies first. Mutually recursive nodes end up in the same `CyclicSCC`.
Keys that do not belong to any node are ignored.

```haskell
deps :: [(String, String, [String])]
deps = [("main", "main", ["parse", "eval"]), ("parse", "parse", ["lex"]), ("lex", "lex", []), ("eval", "eval", ["apply"]), ("apply", "apply", ["eval"])]

>>> stronglyConnComp deps
[AcyclicSCC "lex",AcyclicSCC "parse",CyclicSCC ["apply","eval"],AcyclicSCC "main"]
>>> flattenSCCs (stronglyConnComp deps)
["lex","parse","apply","eval","main"]
```

see: stronglyConnCompR, SCC, topSort

@fn stronglyConnCompR
stronglyConnCompR :: Ord key => [(node, key, [key])] -> [SCC (node, key, [key])]
module: Data.Graph

Groups nodes into strongly connected components like [[stronglyConnComp]], but returns the whole input triples.

This is useful when you need the keys and dependencies of each node after
grouping.

```haskell
>>> stronglyConnCompR [("a", 1, [2]), ("b", 2, [1]), ("c", 3, [])]
[AcyclicSCC ("c",3,[]),CyclicSCC [("a",1,[2]),("b",2,[1])]]
```

see: stronglyConnComp

@fn flattenSCC
flattenSCC :: SCC vertex -> [vertex]
module: Data.Graph

Returns the vertices of one component as a list.

```haskell
>>> flattenSCC (AcyclicSCC 'a')
"a"
>>> flattenSCC (CyclicSCC "bc")
"bc"
```

see: flattenSCCs

@fn flattenSCCs
flattenSCCs :: [SCC a] -> [a]
module: Data.Graph

Returns the vertices of a list of components as one list, in order.

```haskell
>>> flattenSCCs [AcyclicSCC 1, CyclicSCC [2, 3]]
[1,2,3]
```

see: flattenSCC, stronglyConnComp
