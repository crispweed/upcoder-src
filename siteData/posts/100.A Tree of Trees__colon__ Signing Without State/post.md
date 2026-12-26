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

Start with a tree we can build: the one from the last post, with a million one-time keys, which takes
a minute or so. Its root is our public key.

Now, instead of signing messages with those keys, we use each of them to sign the root of *another*
tree, with a million keys of its own. The keys in these lower trees are the ones that sign messages.

That gives us a million times a million keys, or about 2<sup>40</sup>. As a single tree, that would
take a couple of years to build. But to publish our public key, we only need the root of the top tree,
and that still takes a minute. The lower trees can wait until we need them.

To check a signature, a verifier starts at the bottom. The message's signature leads them to the root of
a lower tree, as in the last post. A one-time key in the top tree has signed that root, and this second
signature leads them to the root of the top tree, which is the public key.

We can go on adding layers in the same way:

%%tree-of-trees.svg|A tree of trees, with three layers of trees of four one-time keys each. At the top
is a single tree, whose root is the public key. Each of its one-time keys signs the root of one of four
trees in the middle layer, and each of their one-time keys signs the root of a tree in the bottom
layer. One path is highlighted, from the public key down to a one-time key in the bottom layer, which
signs the message's digest, 10 01 11. The first two bits of the digest pick key 2 in the top tree, the
next two pick key 1 in the middle tree, and the last two pick key 3 in the bottom tree. Only the three
trees on this path are built for the signature. The others are drawn faint.%%

The trees don't need to be large. With just 256 keys in each, a tree takes a fraction of a second to
build, and eight layers are enough for 2<sup>64</sup> keys.

So that's the answer to the puzzle: the public key is the root of a small tree at the top, and most of the
rest never gets built at all.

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
use it, and throw it away. The next time, we get exactly the same tree, with the same root.

# Let the message choose

That takes care of all the layers but the last. The keys in the bottom layer sign messages, and
messages are all different. How do we make sure that one of these keys never signs two of them?

We could pick a key at random, and make a repeat unlikely. But there's a neater way, which is to
let the message choose the key.

We sign the message's digest, as always. With SHA-256, that's 256 bits. Take the first 8 bits, a number
from 0 to 255, and use it to pick a key in the top tree. That key leads to a tree in the next layer,
where the next 8 bits pick a key, and so on down. With 32 layers, that uses up the whole digest, and
the key we arrive at is the one that signs it.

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
