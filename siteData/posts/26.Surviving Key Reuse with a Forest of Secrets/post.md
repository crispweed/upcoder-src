The hash-based signatures we've seen so far in [this series](/series/4/hash-based-signatures/) all depend on
one strict rule: a key must never sign two different things.

This time we'll look at a kind of key that *can* sign more than once, because each signature gives away so
little of it. It's called FORS, and it's one of the building blocks of SLH-DSA, a standard for digital
signatures whose security rests entirely on hash functions.

<!-- more -->

!!! note "About this series"
    I'm exploring an approach to robust digital signatures, with help from Claude, after recent rumours of crypto breaks.
    It's built around 'hash based signatures', which I found interesting, and these posts follow me working through the details and trying to understand them.

    I'm also using Claude to draft the posts, with a lot of reworking and editing to get to something that communicates the subject well and reads cleanly.
    (I think this works out really well. It helps me understand the subject better myself, and the posts end up much better than either Claude or I would have written alone.)

# Why one-time keys are fragile

In Lamport's scheme, from [the first post](/23/the-oldest-digital-signature/), the private key has a pair of
secrets for each bit of the message digest, and a signature reveals one from each pair.

That's *half* of all the secrets, in a single signature. A second signature reveals about half of what's left,
and after four signatures, a forger can find a message to sign in under an hour.

# Revealing less

So here's the trick: **reveal less of your secrets.**

In Lamport's scheme we signed the digest one bit at a time, with a pair of secrets prepared for each bit.

With FORS we'll combine bits together into values that index into many more prepared secrets.

Take the digest 16 bits at a time. Sixteen bits make a number from 0 to 65,535.
So we have 65,536 secrets prepared, the number indexes into these prepared secrets,
and we reveal the single secret at that position.

Here are 16 bits of digest, signed both ways:

%%slh-fors-share.svg|The same 16 bits of a digest, 1 0 1 1 0 0 1 0 0 1 1 0 0 1 0 1, signed in two ways. At the
top, with Lamport's scheme, each bit has a pair of secrets, one for 0 and one for 1, and the one for that bit is
highlighted. That reveals 16 secrets out of 32. Below, with FORS, the 16 bits are read together as the number
45,669. Under it is a grid of 65,536 cells, one for each secret in the set, too small to make out. A few of
them are magnified below, with a single one highlighted. That reveals 1 secret out of 65,536.%%

A SHA-256 digest is 256 bits, so we need to split this into 16 numbers, each with its own set of 65,536 secrets.
A signature then reveals 16 secrets out of about a million.

# A forest of secrets

That's a lot more secrets than Lamport's scheme needs, and putting hashes for all of these secrets into a public key
would make the key unusably large. (The hashes of a million secrets would come to 32 MB.)

Instead we'll use a trick we already covered in a [previous post](/24/merkle-trees-one-key-for-many-signatures/).

We hash each set into a Merkle
tree, and then hash the 16 roots together. That gives us a public key of just 32 bytes.

So we end up with a forest of 16 trees, with the secrets at their leaves. And that's where the name comes from.
FORS stands for "forest of random subsets".[^fors]

Here's a signature, scaled down to three sets of eight secrets:

%%slh-fors.svg|Three Merkle trees side by side, each with eight secrets at the bottom, numbered 0 to 7. Their
roots are hashed together into the FORS public key at the top. Below each tree are three bits of the digest,
which pick the secret to reveal: 1 0 1 picks secret 5 in the first tree, 0 1 1 picks secret 3 in the second,
and 1 1 0 picks secret 6 in the third. The revealed secrets are highlighted, and so is each one's
authentication path, three hashes per tree. From these, the verifier computes the nodes on the way up to each
tree's root, and from the three roots, the FORS public key.%%

The signature carries each revealed secret, with its authentication path. From those, the verifier works out
the 16 roots, hashes them together, and checks that the result is the public key.

!!! note "Generating secrets"
    We don't have to store the secrets in our private key. As in the previous
    posts, they can all be generated from one secret seed.

# What reuse gives away

Suppose we sign two messages with the same key. A forger who sees both signatures knows two secrets in each set.

To sign a message of their own, they need to know the secret it picks in *every* set. Here's how that looks,
again with three sets of eight. The first signature is the one from the last diagram:

%%slh-fors-repeat.svg|Three sets of eight secrets, numbered 0 to 7, in three rows. In the first row, the first
signature reveals secret 5 from set 1, secret 3 from set 2 and secret 6 from set 3. In the second row, the
second signature reveals secrets 1, 7 and 2. Dotted arrows lead from each of these down to the third row, where
the same secrets are highlighted more faintly, as already known. There, a circle marks the ones a forger's
message needs: secret 1 from set 1 and secret 3 from set 2, which the forger has, and secret 4 from set 3,
circled in red, which is missing.%%

With the real sizes, a message picks a known secret from any one set with a chance of 2 in 65,536. The
forger needs that to happen 16 times over, so they can expect to try about 2<sup>240</sup> messages.

Each signature wears the key down a little more. The number of messages a forger has to try is about:

- 2<sup>203</sup>, after 10 signatures;
- 2<sup>150</sup>, after 100 signatures;
- 2<sup>97</sup>, after 1,000 signatures;
- 2<sup>45</sup>, after 10,000 signatures.

At 10,000 signatures the key is in trouble. But for a few hundred, forging a signature stays far out of reach.
So this is called a *few-time* signature, as against the one-time signatures we had before.

# Choosing what gets signed

There's a catch in those figures. They assume that each signature reveals secrets at random, as far as the forger
is concerned. What if the forger can choose some of the messages that we sign?

They could start from the message they want to forge, and work out the 16 secrets it needs. Then they take some
harmless message, and keep making small changes to the wording, until its digest picks one of those 16
secrets. They ask us to sign it, and we hand them that secret. Then they do the same again for the secrets
still missing.

That takes just 16 signatures, and about 220,000 hashes. An ordinary computer gets through that in under a second.

The way to stop this is to **add some randomness**. For each signature, the signer picks a new random value, and
hashes it together with the message to get the digest. The random value goes in the signature, so
that the verifier can compute the same digest.

The forger can still choose the message, but they can't tell which secrets it will reveal until after we've
signed it. So trying out different wordings gets them nowhere, and we're back to the figures above.[^random]

This isn't state. The signer uses each random value once, and doesn't have to remember it.

# The limit

With the real sizes, a signature is 16 secrets, each with a path of 16 hashes, and the random value. It comes to
**8,736 bytes**, about the same as a Lamport signature. A Lamport key can sign once, and this one can sign hundreds
of times.

That's also about a ninth of the size of the signatures in
[the last post](/25/a-tree-of-trees-signing-without-state/), with no tree of trees. So why not just use this?

The catch is that a FORS key still wears out. For someone who only signs now and then, a few hundred signatures might
be plenty. But a key that's safe up to a limit needs someone to keep count, and that brings back a kind of state.

We can raise the limit by using bigger sets. But to make the public key, we have to generate and hash every secret
in every set. A million secrets take a couple of seconds, even in Python. To keep up with more
signatures, the sets have to grow about as fast as the number of signatures does. For a key that never
wears out in practice, we're back to trees that are too big to build.

# Next

We have two approaches to the problem of signing state now, but each has its own problem. The tree of trees never wears out, but its
signatures are huge. FORS can provide smaller signatures, but only a limited number of them.

In the next post, we'll put the two together, and that gives us SLH-DSA.
(To catch it when it comes out, you could follow my [RSS Feed](/feed).)

[^fors]: FORS is specified as part of SLH-DSA, in NIST FIPS 205,
    [Stateless Hash-Based Digital Signature Standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf)
    (2024), with different sizes from the ones here. The idea of revealing a small selection of secrets, chosen by a
    hash of the message, is much older. Leslie Lamport's
    [report from 1979](https://www.microsoft.com/en-us/research/publication/constructing-digital-signatures-one-way-function/)
    signs a document by revealing 20 secrets out of 40.

[^random]: The forger can pick any random value they like for their own forgery, but that's just another way to
    try a different digest, and the figures already count every try. One side effect is that signing the
    same message twice now reveals different secrets, so it wears the key down like any other signature.
    SLH-DSA also mixes a secret from the private key into the random value, so that it stays unpredictable even if
    the signer's random numbers turn out to be poor.
