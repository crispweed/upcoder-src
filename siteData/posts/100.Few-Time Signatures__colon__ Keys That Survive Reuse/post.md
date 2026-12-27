This post builds on three others in [a series](/series/4/hash-based-signatures/) where I work
through and try to understand the mechanisms behind SLH-DSA, a standard for digital signatures whose
security rests entirely on hash functions.

Last time we got rid of the signer's state, but ended up with signatures of 77 KB.

This time we'll get that down to under 8 KB, with a kind of key that isn't ruined by being used twice.

<!-- more -->

!!! note "About this series"
    I'm exploring an approach to robust digital signatures, with help from Claude, after recent rumours of crypto breaks.
    It's built around 'hash based signatures', which I found interesting, and these posts follow me working through the details and trying to understand them.

    I'm also using Claude to draft the posts, with a lot of reworking and editing to get to something that communicates the subject well and reads cleanly.
    (I think this works out really well. It helps me understand the subject better myself, and the posts end up much better than either Claude or I would have written alone.)

# The story so far

In [the first post](/23/the-oldest-digital-signature/) we built *one-time* signatures out of nothing but
a hash function. In [the second](/24/merkle-trees-one-key-for-many-signatures/) we hashed lots of one-time
keys together into a *Merkle tree*, with a single root as the public key for all of them.

In [the third](/25/a-tree-of-trees-signing-without-state/) we linked small Merkle trees together
into a *tree of trees*, where one-time keys in each sub-tree sign the roots of the sub-trees below. Each
sub-tree is generated from a secret seed and its position, so it always comes out the same, and it only
needs to be built when a signature passes through it.

All of this follows one rule: **a one-time key must never sign two different things.**

To keep to that rule for the messages themselves, we used every bit of the message digest to choose a path
down through the tree of trees, so that two different digests always arrive at different keys. That took
32 layers, and each layer adds to the signature.

So the problem for this post is: **how can we get by with fewer layers?**

# Fewer layers

Let's cut the 32 layers down to 7, with 512 keys in each sub-tree. That still gives us 2<sup>63</sup> keys
in the bottom layer, a number with 19 digits.

Part of the digest still chooses the path, but now it only takes 63 bits. So two different messages can
arrive at the same key.

It won't happen often. By the same birthday problem we met in the second post, a repeat only becomes likely
after about 3.6 billion signatures. But a standard has to work for busy servers as well as for the rest of
us. SLH-DSA allows a key to sign up to 2<sup>64</sup> messages, and by then each of our bottom keys would
have been used twice, on average.

With a one-time key, a single repeat can be enough for a forger. So we need something else at the bottom,
that can stand being used more than once.

# Revealing less

Why is a one-time key so fragile? Think back to Lamport's scheme, from the first post. The key has a pair of
secrets for each bit of the digest, and a signature reveals one from each pair. That's *half* of all the
secrets, in a single signature. A second signature reveals about half of what's left.

So here's the trick: **reveal a much smaller share.**

Instead of one bit at a time, take the digest 12 bits at a time. Twelve bits make a number from 0 to 4,095,
so instead of a pair of secrets, we have a set of 4,096. The signature reveals just the one secret that the
number picks out.

This is what SLH-DSA uses at the bottom. It's called FORS, for "forest of random subsets", and it's a
*few-time* signature.[^lamport] Here are the same 12 bits of a digest, signed both ways:

%%slh-fors-share.svg|The same 12 bits of a digest, 1 0 1 1 0 0 1 0 0 1 1 0, signed in two ways. At the top, with
Lamport's scheme, each bit has a pair of secrets, one for 0 and one for 1, and the one for that bit is
highlighted. That reveals 12 secrets out of 24. Below, with FORS, the 12 bits are read together as the number
2,854. An arrow leads from the number to a single highlighted cell in a large grid of 4,096 tiny cells, one for
each secret in the set. That reveals 1 secret out of 4,096.%%

With 14 of these sets, we can sign 168 bits of digest, by revealing 14 secrets out of 57,344. That's a lot more
secrets than Lamport's scheme needs, but we don't have to store them, since they can all be generated from a seed.

# What a repeat gives away

Suppose two messages do arrive at the same FORS key, and a forger sees both signatures. They now know two
secrets in each set.

To sign a message of their own, they need to know the secret it picks in *every* set. Here's how that looks
with three sets of eight secrets, in place of 14 sets of 4,096:

%%slh-fors-repeat.svg|Three sets of eight secrets, numbered 0 to 7, in three rows. In the first row, the first
signature reveals secret 5 from set 1, secret 3 from set 2 and secret 6 from set 3. In the second row, the
second signature reveals secrets 1, 7 and 2. The third row shows both signatures' secrets together, with a
circle around the ones a forger's message needs: secret 1 from set 1 and secret 3 from set 2, which the
forger has, and secret 4 from set 3, circled in red, which is missing.%%

With the real sizes, a random message picks a known secret from any one set with a chance of 2 in 4,096. The
forger needs that to happen 14 times over, for a chance of 1 in 2<sup>154</sup>.

It was 1 in 2<sup>168</sup> after the first signature, so the repeat did wear the key down a little. Ten
signatures would bring it to about 1 in 2<sup>121</sup>.

And that's only for messages that arrive at this particular key. The digest chooses the path as well as the
secrets, so the forger also has to hit the right one of 2<sup>63</sup> keys, at the same time.

Compare that with a Lamport key, where trying 2<sup>32</sup> messages is enough after four signatures.

# Back to a short public key

We can't publish the hashes of 57,344 secrets, but we already know what to do about that. We hash each set
into a Merkle tree, and then hash the 14 roots together. That gives us one short FORS public key.

Here's a FORS signature, again with three sets of eight:

%%slh-fors.svg|Three Merkle trees side by side, each with eight secrets at the bottom, numbered 0 to 7. Their
roots are hashed together into the FORS public key at the top. Below each tree are three bits of the digest,
which pick the secret to reveal: 1 0 1 picks secret 5 in the first tree, 0 1 1 picks secret 3 in the second,
and 1 1 0 picks secret 6 in the third. The revealed secrets are highlighted, and so is each one's
authentication path, three hashes per tree. From these, the verifier computes the nodes on the way up to each
tree's root, and from the three roots, the FORS public key. A red arrow to the FORS public key comes from a
circled one-time key in the bottom layer, which signs it.%%

The signature carries each revealed secret, with its authentication path. From those, the verifier works out
the FORS public key.

# Putting it together

But how does the verifier know that this FORS key is one of ours?

We put one FORS key below each one-time key in the bottom layer. The one-time key signs the FORS public key,
and the FORS key signs the message digest:

%%slh-tree-of-trees.svg|The tree of trees from the last post, with three layers of trees of four one-time keys
each, and a row of few-time keys, labelled FORS, added below the bottom layer. Red arrows show what is signed. A
circled one-time key in the top tree signs the root of a middle tree, a key in that tree signs the root of a
bottom tree, and a key in that tree signs a FORS key, which is highlighted. The FORS key signs the message
digest. The other trees and FORS keys are drawn faint, as they aren't needed for this signature.%%

Like the sub-trees, each FORS key is generated from the secret seed and its position. So it's always the same
key, and the one-time key above it always signs the same thing.

I like how neatly this works out. Now *every* one-time key in the structure signs just one thing, forever,
however many messages we sign. The only keys that ever sign two different things are the FORS keys, and those
are built to take it.

# SLH-DSA

And that's SLH-DSA. More exactly, with these numbers it's a setting called SLH-DSA-SHAKE-128s. Other settings
have different numbers of layers and sets, but they all work the same way.

There's one more saving in this setting. The posts so far have used hashes of 32 bytes, and here they are 16
bytes. That makes everything in the signature half the size, and halves the number of digits
that each one-time key has to sign, too.

A signature then has:

- the FORS signature: 14 secrets, each with a path of 12 hashes, for 2,912 bytes;
- seven layers, each with a one-time signature and an authentication path, at 704 bytes a layer, for 4,928 bytes;
- 16 bytes for a random value, which we'll come to.

That's **7,856 bytes**, about a tenth of what we had before.

The public key is just 32 bytes: 16 for the root, and 16 for a *public seed*, a random value that is mixed into
the hashes.

!!! note "Are 16-byte hashes enough?"
    Reversing a 16-byte hash takes about 2<sup>128</sup> tries, which is far out of reach.

    In the first post, we saw that a quantum computer could in theory search in the square root of that, so
    2<sup>64</sup> steps. But those steps have to be done one after another, and splitting the search between
    many quantum computers helps very little. NIST rates this setting as about as hard to break as AES-128.

    Finding two inputs with the *same* 16-byte hash is easier, at about 2<sup>64</sup> tries, and in the second
    post, that was enough for a forgery. SLH-DSA closes this off, by mixing the public seed and the position in
    the structure into every hash. Finding just any two inputs that match is then no use. A forger has to
    match one particular hash, in one particular place.

# A bit of randomness

In the last post, signing the same message twice always gave the same signature. With SLH-DSA, it normally
doesn't.

This is because the path is now short enough to attack. If the digest were just a hash of the message, anyone could
work out which path a message will take. Someone who gets us to sign messages for them could then search for lots of
messages that all arrive at the same FORS key, and wear it down on purpose.

So the signer mixes a value into the digest that nobody else can predict. It's made from the message and a
second secret in the private key, and by default, some fresh randomness. It goes in the signature, so
that the verifier can compute the same digest.

There's still no state here. The signer doesn't have to remember any of these values.

# What it costs

SLH-DSA still wears down with use. But after the full 2<sup>64</sup> signatures, a forger would still have to
try more than 2<sup>128</sup> messages.[^wear] Nobody has to keep count.

What we pay is size and time. A signature is 7,856 bytes, where Ed25519 needs 64. And signing builds seven
sub-trees and a FORS key, which is about two million hashes. On one core of an ordinary desktop computer that takes about
half a second, though checking a signature takes less than a millisecond.

For a web server, that's a lot. For signing something like a blog post, it hardly matters.

# Next

That completes the mechanism, from Lamport's pairs of secrets up to a standard that anyone can use today.

I've been working through all this because I want to use it. In the next post, I'll set out the signature scheme
I've settled on, and the reasons for choosing it.
(To catch it when it comes out, you could follow my [RSS Feed](/feed).)

[^lamport]: The idea of revealing a small selection of secrets, chosen by a hash of the message, is an old one too.
    It's in Leslie Lamport's
    [report from 1979](https://www.microsoft.com/en-us/research/publication/constructing-digital-signatures-one-way-function/),
    which signs a document by revealing 20 secrets out of 40. FORS itself, and the rest of SLH-DSA, is specified in NIST
    FIPS 205,
    [Stateless Hash-Based Digital Signature Standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf)
    (2024).

[^wear]: This comes from a simple calculation of how often each FORS key is likely to have been used, and the chance that a
    new message picks only secrets that are already known. It isn't the standard's own security proof.
