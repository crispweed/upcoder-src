This post builds on two others in [a series](/series/4/hash-based-signatures/) where I work
through and try to understand the mechanisms behind SLH-DSA.

SLH-DSA is a standard for digital signatures whose security rests entirely on hash functions.
It should hold up even if AI or quantum computers break the signatures most
of us rely on today.

This time we'll use a tree of trees to sign as
many messages as we like, with no signing state tracked between signatures.

The full tree would be too big to build, but we set things up so that each signature only needs one path through it.

<!-- more -->

!!! note "About this series"
    I'm exploring an approach to robust digital signatures, with help from Claude, after recent rumours of crypto breaks.
    It's built around 'hash based signatures', which I found interesting, and these posts follow me working through the details and trying to understand them.

    I'm also using Claude to draft the posts, with a lot of reworking and editing to get to something that communicates the subject well and reads cleanly.
    (I think this works out really well. It helps me understand the subject better myself, and the posts end up much better than either Claude or I would have written alone.)

# The story so far

In [the first post](/23/the-oldest-digital-signature/) we built a signature out of nothing but a hash
function. The private key is a set of secrets, the public key is made from their hashes, and signing a
message reveals part of what's secret. The catch is that each key can sign only one message.

In [the second post](/24/merkle-trees-one-key-for-many-signatures/) we hashed lots of these one-time keys
together into a *Merkle tree*. The root of the tree gives us a single, short public key for all of them, and
each signature includes a short authentication path, to show that its one-time key belongs to the tree.

But now the signer has to keep track of some *state* (e.g. a counter) to remember which one-time keys have been used,
and this makes the resulting signing setup fragile.
Restore a backup, or run two copies of the signer, and you can end up reusing a one-time key and compromising the mechanism.

With a big enough tree we could do without state, and just pick keys at random.
But the signer has to build the whole tree to find its root, and for a tree
big enough for random key selection to be secure, that would take millions of years.

So the problem for this post is: **how do you publish the root of a tree that's too big to ever
build?**

# One tree to rule them all

Start with a small tree, of the kind we saw in the last post.

%%top-tree.svg|A small Merkle tree, with four one-time keys along the bottom. They are hashed together in
pairs, up to a single root at the top, which is labelled as the public key.%%

The trick is to build just this one tree initially,
in preparation for a larger structure that can be built piecewise, on demand.

This is possible because we can make a one-time key now, and decide what to sign with it later.

We generate a random secret seed, as our private key. This is used to generate keys for the leaves, and the leaves are hashed together up
the tree to the root, as described in the previous post.
The root of this top tree is then our public key, and we can go ahead and publish it.

!!! note "Larger trees"

    The diagrams here show just four one-time
    keys in each tree, to keep things readable, but imagine there are actually 256.

# Build more on demand

When we come to sign a message, we don't sign the message directly with the keys in the top tree.
Instead, these keys each sign the root of *another* tree:

- We choose one of the keys in the top tree, build a new tree to go below it, and sign the new tree's
  root with that key.
- We choose one of the keys in the leaves of the new tree, and do the same again, recursively, for as many layers as we want.
- When we get to the bottom layer, the key we choose there signs the message digest.

With three layers, it looks like this:

%%tree-of-trees.svg|A tree of trees, with three layers of trees of four one-time keys each. At the top is
the same tree as in the last diagram, in the same colour, with a frame around it, labelled as already
built. Its root is the public key. Each of its one-time keys can sign the root of
one of four trees in the middle layer, and each of their one-time keys can sign the root of a tree in the
bottom layer, though only the four trees below one of the middle trees are shown. Red arrows show what is signed, each from a circled
one-time key to the thing it signs: key 2 in the top tree signs the root of a middle tree, key 1 in
that tree signs the root of a bottom tree, and key 3 in that tree signs the message digest. The middle
and bottom trees on this path are in a second colour, for trees built at signing time. All the other
trees are drawn faint, as they haven't been built.%%

%%tree-of-trees-key.svg|The key to the diagram. Cream: built now to sign this message. Faint: not needed,
not yet built. A red circle and arrow: a one-time key signs another root, or the digest.%%

We'll call each of the small trees here a *sub-tree*, to distinguish them from the tree of trees as a whole.

To check the signature, a verifier starts at the bottom and works up through the set of linked sub-trees,
with hash checks for the parts of the path inside sub-trees, and one-time signature checks for the links between them.
If they end up with the public key then the signature is good.

Each layer we add multiplies the number of keys by 256, so eight layers are enough for 2<sup>64</sup>
keys. As a single tree, that would take tens of millions of years to build. This way, we build one
sub-tree to publish the public key, and a few more each time we sign.

# Deterministic trees

Remember that the keys in all of these sub-trees are *one-time* keys, which must not be reused.

Every signature goes through the top tree, which has only 256 keys. After a few hundred signatures,
we must have 'used' some of them more than once. 

But let's clarify the exact rule here. Reusing a one-time key to sign *different* messages is forbidden
because each different message signed reveals more about the key.
So the rule is actually: **a one-time key must never sign two different things.**

Look back at the red arrow signing relationships in the diagram above. To satisfy this rule
**the target of each arrow must be fixed, based on its position in the tree**.
That might seem tricky, since we only generate sub-trees on demand.

We solve this by making the sub-trees *deterministic*, each generated as a function of
its position in the tree of trees.

A sub-tree's position is just the path that leads to it. If we number the keys in each sub-tree from 0, then
the sub-tree at position [2] is the one below key 2 in the top tree, and the sub-tree at position [2, 1] is the one
below key 1 in *that* one.

Recall how we chose a random secret seed for the top tree?
Hashing the seed together with the position when generating each sub-tree makes the whole tree of trees deterministic
and well defined for a given secret seed.

To illustrate this, consider two signatures with paths that start out the same way:

%%shared-tree.svg|Two signatures side by side, each a path down through three layers of sub-trees. The sub-trees
in the middle and bottom layers are drawn as boxes, each with a root at the top, four one-time keys
numbered 0 to 3 along the bottom, and a label saying what it is generated from. In both signatures, key 2
in the top tree signs the root of the middle sub-tree labelled "seed + position 2". A band across both marks
these two sub-trees with "same seed and position, so the same root". In the first signature, key 1 in that sub-tree signs the root of the
sub-tree labelled "seed + position 2, 1", where key 3 signs one message digest. In the second, key 3
signs the root of the sub-tree labelled "seed + position 2, 3", where key 0 signs another message digest.%%

Both go through the sub-tree at position [2]. It's built from the same seed and the same position each time, so
it has the same root, and key 2 in the top tree signs exactly the same thing each time.

# Let the message choose

That takes care of all the layers but the last. The keys in the bottom layer sign messages, and
messages are all different. How do we avoid signing two different messages with the same key?

We could pick a key at random, and just make a repeat very unlikely. But there's a neater way, which is to
let the message choose the key.

We sign the message digest, as always. With SHA-256, that's 256 bits. Take the first 8 bits, a number
from 0 to 255, and use it to pick a key in the top tree. That key leads to a sub-tree in the next layer,
where the next 8 bits pick a key, and so on down. With 32 layers, that uses up the whole digest, and
the key we arrive at is the one that signs it.

Two messages arrive at the same key only if their digests match in every bit. And then the key is
signing the same digest, so it's still only signing one thing.

# No more state

With every sub-tree fully determined by our private key, and the path through the tree of trees fully determined by the message,
there is no longer any state for the signer to track.

Without state to track, we can restore the key from a backup, use it on two servers at once, or
revert a virtual machine to an old snapshot. Signing the same message will always follow the same path,
to the same key, and give the same signature.

All of this comes from a tree of trees with 2<sup>256</sup> keys at the bottom, a number with 78 digits. We build
one sub-tree of 256 keys to make the public key, and 32 of them for each signature.

This idea goes back to the 1980s, and to Oded Goldreich, with the trick of generating the keys on
demand credited to Leonid Levin.[^goldreich]

# The price

The catch, this time, is size.

A signature now needs a one-time signature and an authentication path for each layer. With Winternitz's
chains, that's 2,144 bytes for the one-time signature, and 256 for the path. So that's 2,400 bytes a
layer, and for 32 layers, about **77 KB**.

That might do for signing a software release. For most other things, it's a lot. In comparison, an Ed25519
signature is 64 bytes.

# Next

We need so many layers because we insisted that two messages can never share a key. Suppose we took
most of the layers away. Signatures would be far smaller, but every so often, two messages would
arrive at the same key.

What if there was something at the bottom that could stand being used more than once?

That's how SLH-DSA, the hash-based signature standard NIST published in 2024,[^slh-dsa] gets its
signatures down to a more practical size. It uses the tree of trees from this post, with fewer
layers, and a different kind of signature at the bottom, which is the subject of the next post.
(To catch it when it comes out, you could follow my [RSS Feed](/feed).)

If you'd rather not wait, or want to read about SLH-DSA in more detail,
[SLH-DSA: signatures from nothing but a hash function](https://blog.1k0.in/posts/5/slh_dsa) goes through
the whole scheme, with interactive examples.

[^goldreich]: As credited in the
    [slides](https://csrc.nist.gov/csrc/media/events/workshop-on-cybersecurity-in-a-post-quantum-world/documents/presentations/session5-bernstein-dan.pdf)
    presenting SPHINCS, which later became SLH-DSA, at NIST's workshop in 2015. The version there picks a
    key at random, from a tree 256 levels deep, and its signatures are 0.6 MB.

[^slh-dsa]: NIST FIPS 205,
    [Stateless Hash-Based Digital Signature Standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf)
    (2024).
