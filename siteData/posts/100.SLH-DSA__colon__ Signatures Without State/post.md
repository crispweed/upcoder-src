The [previous post in this series](/24/merkle-trees-one-key-for-many-signatures/) hashed many one-time
keys together into a tree, so that one public key, the tree's root, covers them all. But the signer
has to remember which one-time keys are used, and never use one twice. A restored backup, or a copy
of the key on a second server, can quietly break it.

SLH-DSA, the hash-based signature NIST standardised in 2024, does without that memory. The signer
keeps nothing but the key, which never changes, just as with RSA or Ed25519. It began as SPHINCS,
published in 2015 by a team including Daniel J. Bernstein and Andreas Hülsing. Its successor,
SPHINCS+, was chosen by NIST in 2022, and became SLH-DSA.

This post is about how it manages that. There are three ideas: choosing a one-time key from the
message, rather than with a counter; a tree so large it is never built, only the small parts of it a
signature needs; and, at the bottom, a signature that can safely be used a few times, so that an
occasional repeat does no harm.

<!-- more -->

!!! note "About this series"
    I'm exploring an approach to robust digital signatures, with help from Claude, after recent rumours of crypto breaks.
    It's built around 'hash based signatures', which I found interesting, and these posts follow me working through the details and trying to understand them.

    I'm also using Claude to draft the posts, with a lot of reworking and editing to get to something that communicates the subject well and reads cleanly.
    (I think this works out really well. It helps me understand the subject better myself, and the posts end up much better than either Claude or I would have written alone.)

# Where we left off

A Merkle tree signature, from the last post, is a one-time signature, made with one of the
one-time keys in the tree, together with the *authentication path*: the hashes a verifier needs to
climb from that key's leaf up to the root, which is the public key.

The signer keeps a counter, the index of the next unused one-time key. Using a Winternitz key twice
puts forgery within reach, so the counter must never go back.

# Choosing a leaf from the message

Suppose the signer didn't keep a counter, but instead chose the leaf from the message, by hashing
it: some of the digest's bits give the index of the one-time key to use. There's nothing to
remember. Signing the same message again picks the same leaf, and gives the same signature, which
is harmless.

The trouble is that different messages will sometimes pick the same leaf. With a tree of
2<sup>20</sup> leaves, that's likely to happen within about 1,200 signatures, for the same reason
that a room of 23 people probably has two who share a birthday. And one repeat is enough to put a
Winternitz key within reach of forgery.

Repeats would be rare enough with a much larger tree. But we saw at the end of the last post that
making the key means computing the whole tree, and that a tree of 2<sup>64</sup> leaves can never
be computed.

# A tree of trees

The way round this is to build the large tree out of small ones.

Take a small Merkle tree, of 2<sup>8</sup> one-time keys. Its root is the public key, as before.
But its one-time keys don't sign messages. Each signs the root of another small tree, in a layer
below. The one-time keys of those trees sign the roots of trees in the layer below them, and so on.
Only in the bottom layer do the keys sign anything to do with the message.

SLH-DSA comes in several settings, which we'll come back to. In the one this post follows, the
strongest with small signatures, there are eight layers of trees, each 8 levels high, so the path from
the root down to a key in the bottom layer is 64 levels long. There are 2<sup>64</sup> keys in the
bottom layer, but a signature only touches one tree in each layer:

%%slh-hypertree.svg|A smaller tree of trees, with three layers of trees of four one-time keys each.
At the top is a single tree, whose root is the public key. Each of its one-time keys signs the root
of one of four trees in the middle layer, and each of their one-time keys signs the root of a tree
in the bottom layer. The one-time keys of the bottom trees each sign a few-time key, labelled FORS.
One path is highlighted: a one-time key in the top tree, the middle tree whose root it signs, a
one-time key in that tree, the bottom tree whose root it signs, a one-time key there, and the
few-time key it signs. Only the three trees on this path are computed for the signature. The others
are drawn faint.%%

A signature then carries, for each layer, a one-time signature and its authentication path. The
verifier works up from the bottom. From the bottom one-time signature, they get the one-time public
key, and with the path, the root of the bottom tree. That root is what the next one-time signature
signed, so from it, they get the next one-time public key, and with the next path, the root of the
tree above. At the top, they arrive at the public key, or the signature is bad.

## Trees that are never stored

There are 2<sup>56</sup> trees in the bottom layer, far more than could ever be computed, let alone
stored. They don't need to be. As the last post mentioned, the one-time keys' secrets can be
generated pseudo-randomly from a single secret seed. In SLH-DSA, every secret is a hash of the
seed together with its *address*: which layer, which tree, which key, which chain. So the signer
can compute any tree, from the seed alone, whenever it's needed, and gets the same tree every time.

Making the key only means computing the top tree, to get its root. Signing means computing the
eight trees on the path the message picks, and no others.

## Signing the same thing twice

Every one-time key above the bottom layer signs the root of a particular tree below it. That tree is
always the same, so its root is always the same, and the one-time key always signs the same thing.
Signing it again gives the same one-time signature, and reveals nothing new.

So for the one-time keys in the upper layers, the rule "never sign twice" is kept automatically.
Many signatures pass through the same top tree, and they all reuse its keys, but none of those keys
ever signs two *different* things.

# The path is chosen by the digest

The signer hashes the message, and the digest picks the path: 64 bits of it pick a leaf in each of
the eight layers:

%%slh-digest.svg|The digest of the message, split into parts. The first part, 308 bits, is 22
FORS indices of 14 bits each, which say which few-time secrets to reveal. The rest is eight parts
of 8 bits, one for each layer, from the top layer, 7, to the bottom layer, 0, which say which leaf to
use in each layer. Together, these 64 bits are the path through the tree of trees.%%

The first part of the digest is signed at the bottom, as the next section describes.

The digest isn't just a hash of the message. It also includes a value R, which the signer computes
from the message and a second secret in the private key, and which goes in the signature, so that
the verifier can compute the same digest. Since R depends on a secret, nobody else can tell in
advance which path a message will take. By default, R also mixes in some fresh randomness, so that
signing the same message twice takes a different path. There is a deterministic option, without
it, for devices that can't generate random numbers.

# A signature that can be used a few times

With 2<sup>64</sup> leaves at the bottom, repeats are rare, but they still happen. After
2<sup>32</sup> signatures, about four billion, the chance that two of them have picked the same
bottom key is about 40%. A one-time key signing two different messages is just what we must avoid.

So the bottom layer's keys don't sign the message. Each signs the public key of a *few-time*
signature, one that stays secure when it's used more than once. SLH-DSA's is called FORS, a
"forest of random subsets".

A FORS key has 22 sets of 2<sup>14</sup> secrets, 16,384 in each. To sign, the 308 bits from the
first part of the digest are split into 22 numbers of 14 bits, and each picks one secret from its
set to reveal. So a signature reveals just 22 of the key's 360,448 secrets.

Each set's secrets are hashed into a Merkle tree, and the 22 roots are hashed together into the
FORS public key. The signature carries, for each revealed secret, its authentication path, so that
the verifier can climb from the secret to its tree's root, and from the 22 roots compute the FORS
public key. Here are three trees of eight secrets, in place of 22 of 16,384:

%%slh-fors.svg|Three Merkle trees side by side, each with eight secrets at the bottom, numbered 0 to
7. Their roots are hashed together into the FORS public key at the top. Below each tree are three
bits of the digest, which pick the secret to reveal: 1 0 1 picks secret 5 in the first tree, 0 1 1
picks secret 3 in the second, and 1 1 0 picks secret 6 in the third. The revealed secrets are
highlighted, and so is each one's authentication path, three hashes per tree. From these, the
verifier computes the nodes on the way up to each tree's root, and from the three roots, the FORS
public key.%%

The verifier doesn't know the FORS public key in advance. They compute it from the signature, and
it's then checked by the one-time signature above it, in the bottom tree, which signed it.

The idea is an old one. Lamport's own report of 1979 signed a message by revealing a subset of a
key's secrets, chosen by a hash of the message, rather than one secret of each pair.

## Why a repeat does no harm

Suppose a forger has seen one FORS signature. They know 22 secrets, one in each set. To sign a new
message with the same FORS key, they need one whose digest picks, in every one of the 22 sets, a
secret they know. Each set has 16,384 secrets, so for each set that's a chance of 1 in
2<sup>14</sup>, and for all 22 sets together, 1 in 2<sup>308</sup>.

After a second signature with the same key, they know two secrets in each set, and the chance goes
up to about 1 in 2<sup>286</sup>. After ten, it's about 1 in 2<sup>235</sup>. Each signature wears
the key down a little, but it takes many before it matters.

This is the gradual wearing down we saw with Lamport keys in the first post. A Lamport key reveals
half its secrets with each signature, so it wears down fast. A FORS key reveals one secret in
16,384 in each set, so it wears down slowly.

## Across the whole key

The forger doesn't get to choose which FORS key a new message uses, since the digest chooses that
too. So what matters is how much the FORS keys have been used, all together.

FIPS 205, the standard, allows a key to sign up to 2<sup>64</sup> messages. That's as many signatures
as there are FORS keys, so on average each is used once, and some are used ten times or more.
Counting how often each is likely to have been used, here's roughly how many messages a forger
would have to try:

- after 2<sup>40</sup> signatures, about 2<sup>332</sup>;
- after 2<sup>50</sup>, about 2<sup>315</sup>;
- after 2<sup>60</sup>, about 2<sup>283</sup>;
- after 2<sup>64</sup>, about 2<sup>256</sup>;
- after 2<sup>70</sup>, about 2<sup>172</sup>;
- after 2<sup>72</sup>, about 2<sup>131</sup>.

Up to 2<sup>64</sup> signatures, that's at least as hard as breaking the 256-bit hash itself. Past
that, it falls away quickly. But 2<sup>64</sup> is a lot of signatures: as FIPS 205 points out,
signing ten billion messages a second, it would take over 58 years.

So the key still wears down with use. It's just that it would take more signatures than anyone will
make before it matters, and the signer doesn't have to remember anything to keep it that way.

# What a signature carries

Putting it together, a signature in this setting, with 32-byte hashes, is:

- R, the value that went into the digest: 32 bytes;
- the FORS signature: 22 secrets, each with an authentication path of 14 hashes, 10,560 bytes;
- for each of the eight layers, a Winternitz signature of 67 values and an authentication path of 8
  hashes, 2,400 bytes a layer, 19,200 bytes in all.

That's 29,792 bytes, about 29 KB. The public key is 64 bytes: the root, and a public seed, which
goes into every hash to keep different keys' hashes apart. The private key is the secret seed, the
second secret used for R, and a copy of the public key, 128 bytes in all.

# The cost

The price for doing without state is paid in size, and in time.

The signatures are large: about 29 KB, against 64 bytes for Ed25519. Verifying is quick, since it
only climbs the paths. But signing computes eight trees of 256 Winternitz keys each, and the FORS
key's 22 trees of 16,384 secrets: a few million hashes. With OpenSSL on one core of an ordinary
desktop computer, signing takes about a third of a second with the SHA-2 version, and about 0.8
seconds with the SHAKE version. Verifying takes about a millisecond.

FIPS 205 offers other settings, which trade these off. Each strength has an "s" setting, for small
signatures, which is the one above, and an "f" setting, for fast signing. The fast version at the
same strength signs about ten times faster, but its signatures are about 49 KB. At the lowest
strength, the small setting's signatures are 7,856 bytes.

For a server signing thousands of messages a second, that's a real cost. For a key that signs
rarely, it hardly matters. And in return, the only thing its security rests on is the hash
function.

# Next

This series started from a setup for signing, whose root key, the one that stands for the owner's
identity, is an SLH-DSA key. The next post is about why: why a key that signs rarely but
has to last should rest on the oldest and simplest assumption, and what does the everyday signing
instead.
(To catch it when it comes out you could follow my [RSS Feed](/feed).)
