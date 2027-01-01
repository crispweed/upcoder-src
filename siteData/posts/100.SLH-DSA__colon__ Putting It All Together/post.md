This post builds on four others in [a series](/series/4/hash-based-signatures/) where I work
through and try to understand the mechanisms behind SLH-DSA, a standard for digital signatures whose
security rests entirely on hash functions.

We now have all the main parts. This time we'll put them together, and then look at how the same parts can be
put together in different ways.

<!-- more -->

!!! note "About this series"
    I'm exploring an approach to robust digital signatures, with help from Claude, after recent rumours of crypto breaks.
    It's built around 'hash based signatures', which I found interesting, and these posts follow me working through the details and trying to understand them.

    I'm also using Claude to draft the posts, with a lot of reworking and editing to get to something that communicates the subject well and reads cleanly.
    (I think this works out really well. It helps me understand the subject better myself, and the posts end up much better than either Claude or I would have written alone.)

# The story so far

In [the third post](/25/a-tree-of-trees-signing-without-state/) we linked small Merkle trees together
into a *tree of trees*, where one-time keys in each sub-tree sign the roots of the sub-trees below. That
gives us as many keys as we like, without having to build them all. But to be sure that no one-time key ever
signed two different messages, we needed 32 layers, and signatures of 77 KB.

In [the last post](/26/surviving-key-reuse-with-a-forest-of-secrets/) we saw FORS, a *few-time* key that can
sign more than once. Its signatures are much smaller, but each one wears the key down, so it only lasts for a
limited number of them.

Each of these solves the other's problem.

# Fewer layers

Let's cut the 32 layers down to 7, with 512 keys in each sub-tree. That still gives us 2<sup>63</sup> keys
in the bottom layer, a number with 19 digits.

Part of the digest still chooses the path, but now it only takes 63 bits. So two different messages can
arrive at the same key.

It won't happen often. By the same birthday problem we met in the second post, a repeat only becomes likely
after about 3.6 billion signatures. But we'd like a key that works for busy servers as well as for the rest of
us. SLH-DSA allows a key to sign up to 2<sup>64</sup> messages, and by then each of our bottom keys would
have been used twice, on average.

A one-time key can't take that, but a FORS key can. So we put one FORS key below each one-time key in the bottom
layer. The one-time key signs the FORS public key, and the FORS key signs the message digest:

%%slh-tree-of-trees.svg|The tree of trees from the third post, with three layers of trees of four one-time keys
each, and a row of few-time keys, labelled FORS, added below the bottom layer. Red arrows show what is signed. A
circled one-time key in the top tree signs the root of a middle tree, a key in that tree signs the root of a
bottom tree, and a key in that tree signs a FORS key, which is highlighted. The FORS key signs the message
digest. The other trees and FORS keys are drawn faint, as they aren't needed for this signature.%%

Like the sub-trees, each FORS key is generated from the secret seed and its position. So it's always the same
key, and the one-time key above it always signs the same thing.

Now *every* one-time key in the structure signs just one thing, forever, however many messages we sign. The only
keys that ever sign two different things are the FORS keys, and those are built to take it.

# What we get

Let's use the FORS key from the last post, just as it was, and the same 32-byte hashes as before.[^digest]
A signature then has:

- the FORS signature, at 8,736 bytes, including the random value that is hashed with the message;
- seven layers, each with a one-time signature and an authentication path, at 2,432 bytes a layer.

That comes to 25,760 bytes, or about **26 KB**. It's a third of what we had with the tree of trees alone.

And the key no longer wears out in practice. The FORS key on its own was in trouble after 10,000 signatures. Here,
the signatures are spread over so many FORS keys that after 2<sup>64</sup> of them, a forger would still have
to try about 2<sup>215</sup> messages.[^wear] So nobody has to keep count.

The random value has an extra job now. In the last post it stopped a forger from choosing which secrets
we reveal. Here it also stops them from steering lots of messages to the same FORS key, to wear it down on purpose.

This is how SLH-DSA works. The standard adds some refinements, but these are its main parts, and this is how they fit together.

# Turning the dials

I chose the numbers above to keep things simple, and they aren't the only ones that work.

Take the number of layers. The path needs 63 bits, and we split them into 7 layers of 9 bits. We could have 21
layers of 3 bits instead, with just 8 keys in each sub-tree. There are just as many keys at the bottom, but now:

- **Signatures are bigger.** Each layer adds a one-time signature, so 21 layers bring us to about 56 KB.
- **Signing the layers is much faster.** For each signature we build 21 sub-trees of 8 keys, so 168 one-time keys, where
  before it was 7 sub-trees of 512, so 3,584.

The FORS key has dials of its own. Bigger sets of secrets make it last longer, but it takes more work to
build. More sets also make it last longer, but each one adds to the signature.

And then there's the length of the hashes. Nearly everything in a signature is a hash, or a secret of the same
length, so shorter hashes make everything smaller. They also leave a forger with less work to do.

SLH-DSA doesn't leave us to choose all of these for ourselves. It gives a fixed list, with three
lengths of hash, and a *small* and a *fast* version for each:[^slh-dsa]

| Name | Hashes | Layers | Keys in each sub-tree | FORS sets | Signature |
|---|---|---|---|---|---|
| 128s | 16 bytes | 7 | 512 | 14 of 4,096 | 7,856 bytes |
| 128f | 16 bytes | 22 | 8 | 33 of 64 | 17,088 bytes |
| 192s | 24 bytes | 7 | 512 | 17 of 16,384 | 16,224 bytes |
| 192f | 24 bytes | 22 | 8 | 33 of 256 | 35,664 bytes |
| 256s | 32 bytes | 8 | 256 | 22 of 16,384 | 29,792 bytes |
| 256f | 32 bytes | 17 | 16 | 35 of 512 | 49,856 bytes |

The number in the name is the length of the hashes in bits, and the letter is for small or fast. Each of these
comes in two versions, one for each of two families of hash function, SHA-2 and SHAKE. So that's twelve settings in
all, with names like SLH-DSA-SHA2-128s.

# Rearranging the parts

We can also put the parts together differently, if we know something about how the key will be used.

**If the key won't sign very often,** it doesn't need so many FORS keys at the bottom, and a shallower structure will do.
NIST has drafted some extra settings for SLH-DSA along these lines, for keys that sign up to 2<sup>24</sup> messages, or about 17
million.[^limited] They go all the way down to one layer, so the tree of trees becomes a single tree, with FORS keys
below it. The smallest signatures are then 3,856 bytes, about half the size of the smallest in the table.

**If the signer can keep count,** we don't need FORS. The signer uses each key in the bottom layer once, in order,
to sign a message directly. Nothing gets reused, so we can have a tree of trees with just a few layers, and much
smaller signatures. But then we're back to keeping state, with the risks we saw in
[the second post](/24/merkle-trees-one-key-for-many-signatures/). The two standard schemes that work like
this, XMSS and LMS, both have versions with a tree of trees.[^stateful]

So these are all built from the same few parts: one-time keys, Merkle trees, trees of trees, and, where a key might
get used more than once, a forest of secrets.

# Next

That takes us from Lamport's pairs of secrets up to a standard that anyone can use today.

There's more to look at. For example, the smallest signatures in the table depend on 16-byte hashes, half the
length of the ones we've been using. Is that really enough? And with all these settings, which one should you
choose? I'll come back to these in future posts.
(To catch them when they come out, you could follow my [RSS Feed](/feed).)

In the meantime, if you'd like to see the details of one setting,
[SLH-DSA: signatures from nothing but a hash function](https://blog.1k0.in/posts/5/slh_dsa) goes through
the whole of SLH-DSA-SHA2-128s, with interactive examples.

[^digest]: There's one change. We need 63 bits of digest to choose the path, and 256 for the FORS key, so 319 bits
    altogether. That's more than SHA-256 gives us, so the digest has to come from a hash function with a longer
    output, such as SHA-512.

[^wear]: This comes from a simple calculation of how often each FORS key is likely to have been used, and the chance that a
    new message picks only secrets that are already known. It isn't a security proof, and it counts tries on
    ordinary computers, not quantum ones.

[^slh-dsa]: NIST FIPS 205,
    [Stateless Hash-Based Digital Signature Standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf)
    (2024). The settings are in Table 2.

[^limited]: NIST SP 800-230,
    [Additional SLH-DSA Parameter Sets for Limited Signature Use Cases](https://csrc.nist.gov/pubs/sp/800/230/ipd)
    (initial public draft, 2026).

[^stateful]: These are called XMSS<sup>MT</sup>, in [RFC 8391](https://www.rfc-editor.org/rfc/rfc8391), and HSS, in
    [RFC 8554](https://www.rfc-editor.org/rfc/rfc8554).
