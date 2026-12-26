This post builds on two earlier ones, in [a series](/series/4/hash-based-signatures/) where I work
through the mechanisms behind SLH-DSA. That's a standard for digital signatures based on nothing but a
hash function, which promises to stay secure even if AI or quantum computers break the signatures most
of us rely on today.

This time we get to one of its main parts, a tree of trees. We'll use it to make a key that can sign as
many messages as we like, with nothing to keep track of from one signature to the next. The full tree is
far too big to ever build, but it turns out that we don't need to.

<!-- more -->

!!! note "About this series"
    I'm exploring an approach to robust digital signatures, with help from Claude, after recent rumours of crypto breaks.
    It's built around 'hash based signatures', which I found interesting, and these posts follow me working through the details and trying to understand them.

    I'm also using Claude to draft the posts, with a lot of reworking and editing to get to something that communicates the subject well and reads cleanly.
    (I think this works out really well. It helps me understand the subject better myself, and the posts end up much better than either Claude or I would have written alone.)

# The story so far

[The first post](/23/the-oldest-digital-signature/) built a signature out of nothing but a hash
function. The private key is a set of secrets, the public key is made from their hashes, and signing a
message reveals part of what's secret. The catch is that each key can sign only one message. Signing a
second reveals more, and can be enough for a forger to sign messages of their own.

[The second post](/24/merkle-trees-one-key-for-many-signatures/) hashed lots of these one-time keys
together into a *Merkle tree*. The root of the tree is a single, short public key for all of them, and
each signature includes a short *authentication path*, to show that its one-time key belongs to the tree.

But now the signer has to remember which one-time keys are used. This is called *state*, and it's easy
to get wrong. Restore a backup, or run two copies of the signer, and the same one-time key can end up
signing two different messages.

With a big enough tree, we could do without the state, since we could pick keys at random and practically
never pick the same one twice. But the signer has to build the whole tree to find its root, and for a tree
that big, that would take millions of years.

So that's the problem for this post: **how do you publish the root of a tree that's too big to ever
build?**

# Only build the top

Start with a small tree, of the kind we saw in the last post. The diagrams here have just four one-time
keys in each tree, to keep them readable, but let's say it's really 256:

%%top-tree.svg|A small Merkle tree, with four one-time keys along the bottom. They are hashed together in
pairs, up to a single root at the top, which is labelled as the public key.%%

That takes a fraction of a second to build. Its root is our public key, and we can publish it already.

We won't sign messages with the keys in this tree. Instead, each of them will sign the root of *another*
tree. But we don't need to build those other trees yet, because we can make a one-time key now, and
decide what to sign with it later.

# Build the rest when we sign

Some time later, we have a message to sign. That's when we build more trees:

- We choose one of the keys in the top tree, build a new tree to go below it, and sign the new tree's
  root with that key.
- We choose one of the keys in the new tree, and do the same again, for as many layers as we want.
- When we get to the bottom layer, the key we choose there signs the message's digest.

With three layers, it looks like this:

%%tree-of-trees.svg|A tree of trees, with three layers of trees of four one-time keys each. At the top is
the same tree as in the last diagram, in the same colour, with a frame around it, labelled as already
built. Its root is the public key. Each of its one-time keys can sign the root of
one of four trees in the middle layer, and each of their one-time keys can sign the root of a tree in the
bottom layer, though only the four trees below one of the middle trees are shown. Red arrows show what is signed, each from a circled
one-time key to the thing it signs: key 2 in the top tree signs the root of a middle tree, key 1 in
that tree signs the root of a bottom tree, and key 3 in that tree signs the message's digest. The middle
and bottom trees on this path are in a second colour, for trees built at signing time. All the other
trees are drawn faint, as they haven't been built.%%

%%tree-of-trees-key.svg|The key to the diagram. Cream: built now to sign this message. Faint: not needed,
not yet built. A red circle and arrow: a one-time key signs another root, or the digest.%%

The tree at the top is the one we already had. The other two solid trees are built now, at signing time.
The faded trees aren't needed for this signature, and if it's the first one we make, they have never been
built at all.

To check the signature, a verifier starts at the bottom. The signature on the message leads them to the
root of the bottom tree, as in the last post. The signature on that root leads them to the root of the
tree above, and so on up to the root of the top tree, which is the public key.

So why couldn't we do this with a single big tree? There, each node is a hash of what's below it, so we
can't work out the root until everything below it exists. Here, the trees are linked by signatures
instead, and a signature can be added later.

Each layer we add multiplies the number of keys by 256, so eight layers are enough for 2<sup>64</sup>
keys. As a single tree, that would take tens of millions of years to build. This way, we build one small
tree to publish the public key, and a few more each time we sign.

# Isn't that reusing keys?

There seems to be a problem with this. Every signature goes through the top tree, which has only 256
keys. After a few hundred signatures, we must have used some of them twice.

But think about why reusing a one-time key is dangerous. Each signature reveals some of the key's
secrets, and signing something *different* reveals more of them. Signing the *same* thing again just
gives the same signature, and a forger learns nothing new.

So the rule we really need is this: **a one-time key must never sign two different things.**

A key in the top tree only ever signs one thing, the root of the tree below it. As long as that tree
is always the same, we can use the key as often as we like.

And we can make sure it is always the same. As in the last post, the one-time keys are all generated
from a single secret seed. We hash the seed together with a key's position, meaning which layer, which
tree and which key, to get that key's secrets. So whenever we need a tree, we build it from the seed,
use it, and throw it away. The next time, we get exactly the same tree, with the same root. That goes for
the top tree too, so we don't even need to keep that one.

# Let the message choose

That takes care of all the layers but the last. The keys in the bottom layer sign messages, and
messages are all different. How do we make sure that one of these keys never signs two of them?

We could pick a key at random, and make a repeat unlikely. But there's a neater way, which is to
let the message choose the key.

We sign the message's digest, as always. With SHA-256, that's 256 bits. Take the first 8 bits, a number
from 0 to 255, and use it to pick a key in the top tree. That key leads to a tree in the next layer,
where the next 8 bits pick a key, and so on down. With 32 layers, that uses up the whole digest, and
the key we arrive at is the one that signs it.

In the diagram above, with only four keys in each tree, two bits are enough to pick one. The path shown
there is the one for the digest 10 01 11: key 2 in the top tree, counting from 0, then key 1, then key 3.

Two messages arrive at the same key only if their digests match in every bit. And then the key is
signing the same digest, so it's still only signing one thing.

Now the rule holds everywhere in the tree, without the signer having to remember which keys are used.

# No more state

The signer has no state left to keep. The private key is now just the seed, and it never changes. So all
the things that were dangerous in the last post are safe again. We can restore the key from a backup, use it on two servers at once, or
revert a virtual machine to an old snapshot. Signing the same message will always follow the same path,
to the same key, and give the same signature.

All of this comes from a tree with 2<sup>256</sup> keys at the bottom, a number with 78 digits. We build
one tree of 256 keys to make the public key, and 32 of them for each signature.

This idea goes back to the 1980s, and to Oded Goldreich, with the trick of generating the keys on
demand credited to Leonid Levin.[^goldreich]

# The price

The catch, this time, is size.

A signature now needs a one-time signature and an authentication path for each layer. With Winternitz's
chains, that's 2,144 bytes for the one-time signature, and 256 for the path. So that's 2,400 bytes a
layer, and for 32 layers, about **77 KB**.

That would do for signing a software release. For most other things, it's a lot: an Ed25519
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

If you'd rather not wait, or want to see more of the details,
[SLH-DSA: signatures from nothing but a hash function](https://blog.1k0.in/posts/5/slh_dsa) goes through
the whole scheme, with interactive examples you can try to forge. Its author posted it in the
[discussion of the first post](https://news.ycombinator.com/item?id=50904975).

[^goldreich]: As credited in the
    [slides](https://csrc.nist.gov/csrc/media/events/workshop-on-cybersecurity-in-a-post-quantum-world/documents/presentations/session5-bernstein-dan.pdf)
    presenting SPHINCS, which later became SLH-DSA, at NIST's workshop in 2015. The version there picks a
    key at random, from a tree 256 levels deep, and its signatures are 0.6 MB.

[^slh-dsa]: NIST FIPS 205,
    [Stateless Hash-Based Digital Signature Standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf)
    (2024).
