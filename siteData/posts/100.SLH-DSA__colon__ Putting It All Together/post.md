This post builds on four others in [a series](/series/4/hash-based-signatures/) where I work
through and try to understand the mechanisms behind SLH-DSA, a standard for digital signatures whose
security rests entirely on hash functions.

We now have all the parts. This time we'll put them together, and end up with signatures of under 8 KB, from a key
that nobody has to keep count for.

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

In the last post we saw FORS, a *few-time* key that can sign more than once. But each signature wears it down, so it
only lasts for a limited number of them.

Each of these solves the other's problem.

# Fewer layers

Let's cut the 32 layers down to 7, with 512 keys in each sub-tree. That still gives us 2<sup>63</sup> keys
in the bottom layer, a number with 19 digits.

Part of the digest still chooses the path, but now it only takes 63 bits. So two different messages can
arrive at the same key.

It won't happen often. By the same birthday problem we met in the second post, a repeat only becomes likely
after about 3.6 billion signatures. But a standard has to work for busy servers as well as for the rest of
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

# SLH-DSA

And that's SLH-DSA. More exactly, with these numbers it's a setting called SLH-DSA-SHAKE-128s. Other settings
have different numbers of layers and sets, but they all work the same way.

Its FORS keys are smaller than the one in the last post, with 14 sets of 4,096 secrets, since each one only
has to survive a few signatures.

There's one more saving in this setting. The posts so far have used hashes of 32 bytes, and here they are 16
bytes. That makes everything in the signature half the size, and halves the number of digits
that each one-time key has to sign, too.

A signature then has:

- the FORS signature: 14 secrets, each with a path of 12 hashes, for 2,912 bytes;
- seven layers, each with a one-time signature and an authentication path, at 704 bytes a layer, for 4,928 bytes;
- 16 bytes for the random value that is hashed with the message.

That's **7,856 bytes**, about a tenth of what we had with the tree of trees alone.

As in the last post, the random value stops a forger from choosing which secrets we reveal. Here it also stops
them from steering lots of messages to the same FORS key, to wear it down on purpose.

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

# What it costs

SLH-DSA still wears down with use. But after the full 2<sup>64</sup> signatures, a forger would still have to
try more than 2<sup>128</sup> messages.[^wear] Nobody has to keep count.

What we pay is size and time. A signature is 7,856 bytes, where Ed25519 needs 64. And signing builds seven
sub-trees and a FORS key, which is about two million hashes. On one core of an ordinary desktop computer that takes about
half a second, though checking a signature takes less than a millisecond.

For a web server, that's a lot. For signing something like a blog post, it hardly matters.

# Next

That completes the mechanism, from Lamport's pairs of secrets up to a standard that anyone can use today.[^slh-dsa]

For the details of how each part works,
[SLH-DSA: signatures from nothing but a hash function](https://blog.1k0.in/posts/5/slh_dsa) goes through
the whole scheme, with interactive examples.

In the next post, I'll set out the signature scheme I've settled on, and the reasons for choosing it.
(To catch it when it comes out, you could follow my [RSS Feed](/feed).)

[^wear]: This comes from a simple calculation of how often each FORS key is likely to have been used, and the chance that a
    new message picks only secrets that are already known. It isn't the standard's own security proof.

[^slh-dsa]: NIST FIPS 205,
    [Stateless Hash-Based Digital Signature Standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf)
    (2024).
