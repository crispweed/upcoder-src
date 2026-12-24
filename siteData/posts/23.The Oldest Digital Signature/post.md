Almost every digital signature in use today rests on a problem from number theory: factoring large
numbers for RSA, or discrete logarithms on an elliptic curve for ECDSA and Ed25519. A large enough
quantum computer would solve both.

There is another kind of signature, which needs nothing but a hash function. It is also the oldest.

Around 1975, Whitfield Diffie described the problem of a digital signature to Leslie Lamport, at a
coffee house in Berkeley, and Lamport immediately proposed a solution. He later wrote that it "was
the first digital signature algorithm". Half a century on, a descendant of that idea, SLH-DSA, is
the signature standard we trust most to survive quantum computers.

This is the first of [a series of posts](/series/4/hash-based-signatures/) on how that works,
starting with Lamport's scheme.

<!-- more -->

!!! note "About this series"
    I'm exploring an approach to robust digital signatures, with help from Claude, after recent rumours of crypto breaks.
    It's built around 'hash based signatures', which I found interesting, and these posts follow me working through the details and trying to understand them.

    I'm also using Claude to draft the posts, with a lot of reworking and editing to get to something that communicates the subject well and reads cleanly.
    (I think this works out really well. It helps me understand the subject better myself, and the posts end up much better than either Claude or I would have written alone.)

# A one-way function

Our fundamental building block here is a cryptographic hash function, such as SHA-256.
It takes input of any length,
gives a fixed-size output (32 bytes for SHA-256), and is easy to compute in one direction only.
Given an output, nobody knows a way to find an input that hashes to it, short of trying inputs
until one fits. With 2<sup>256</sup> possible outputs, that's hopeless.

# Signing one bit

Start with a message of just one bit. The signer picks two random 32-byte secrets, one for 0 and one
for 1, and keeps them as the private key. The public key is their two hashes.

To sign 0, the signer reveals the secret for 0. Anyone can hash it and see that it matches the
public key's first half. To sign 1, the signer reveals the secret for 1 instead.

Without the other secret, it should be infeasible for a forger to change a signature to sign the other bit instead.

# Signing a message

We can extend this to sign longer messages by using a pair of secrets for each bit.

Lamport's scheme appears in Diffie and
Hellman's "New Directions in Cryptography" (1976), the paper that brought public-key cryptography
into the open, in just this form: a pair of secrets for each bit of the message, with their images
under a one-way function published. They note that "the receiver is incapable of forging a change
in even one bit".[^lamport]

To sign the bits in the message directly we would need keys as long as the message, so in practice we
sign a hash of the message instead.

%%lamport-signature.svg|The first eight positions of a Lamport key, side by side, one
for each bit of the digest. Each position has two secrets, one for 0 and one for 1, and the public
key is the hash of each. The digest begins 1 0 1 1 0 0 1 0, and at each position the signature
reveals the secret for that bit, shown highlighted.%%

The verifier hashes the message, and for each bit of the digest, hashes the revealed secret and
compares it with the matching half of the public key.

Hashing the message with SHA-256 gives 256 bits of digest, and then we need 256 pairs of secrets.

In Python, the whole scheme fits on a page:

```python
import hashlib
import secrets

def H(data):
    return hashlib.sha256(data).digest()

def Bits(digest):
    return [(byte >> (7 - i)) & 1 for byte in digest for i in range(8)]

def KeyGen():
    private_key = [(secrets.token_bytes(32), secrets.token_bytes(32)) for _ in range(256)]
    public_key = [(H(s0), H(s1)) for s0, s1 in private_key]
    return private_key, public_key

def Sign(private_key, message):
    return [private_key[i][bit] for i, bit in enumerate(Bits(H(message)))]

def Verify(public_key, message, signature):
    return len(signature) == 256 and all(
        H(secret) == public_key[i][bit]
        for i, (secret, bit) in enumerate(zip(signature, Bits(H(message)))))
```

The drawback for this scheme is size.
Let's compare the amount of data needing to be stored for the public key and signature with a modern
scheme such as Ed25519.
The public key for Lamport's scheme is 512 hashes, which come to 16 KB, and a signature is 256 secrets,
which comes to 8 KB. For Ed25519, the public key is 32 bytes, and its signature 64 bytes.

# Forging means reversing the hash

Suppose a forger has seen a signature, and wants to sign a different message. Its digest will
differ from the signed one in about half its bits, and at every one of them the forger needs the
secret that wasn't revealed. All they have is its hash in the public key.

The forger could instead search for a message whose digest matches the signed one in every bit, but
that means finding two messages with the same digest. So either way, forging means breaking the
hash function, and nothing else. There's no number theory, and no mathematical structure for an
attacker to work on.

# Smaller signatures with hash chains

In 1979, Robert Winternitz found a way to make these signatures much smaller. Rather than sign
one bit with each secret, a chain of hashes can sign several bits in one go.

Let's start by looking at what a chain of hashes gives us, if we take 4 bits at a time,
each 4 bits making a digit from 0 to 15.

The signer picks a secret and hashes it 15 times in a
row. The end of that chain goes in the public key. To sign the digit 5, the signer reveals the
secret hashed 5 times. The verifier hashes that 10 more times, and checks that it reaches the end
of the chain in the public key:

%%winternitz-chain.svg|A chain of sixteen values, from the secret at position 0 to the public key
at position 15, each the hash of the one before. To sign the digit 5, the signer hashes the secret
5 times and reveals the result. The verifier hashes it 10 more times, and checks that it arrives
at the public key.%%

There's a catch, though. Anyone can hash forwards along a chain. From the value for 5, a forger can
work out the value for 6, or for any higher digit, without knowing the secret. Only the values for
5 and below are out of their reach. So a value on the chain doesn't really sign "the digit is 5".
It signs "the digit is at least 5".

## A pair of chains

The fix is a second chain, running the other way. On it, the signer signs 15 minus the digit: for
the digit 5, the value hashed 10 times. Laid out back to front, under the first chain, it lines up
with the first chain's value:

%%winternitz-pair.svg|Two chains of sixteen values. The first runs from its secret on the left to
its public key on the right, and the second runs the other way, from its secret on the right to its
public key on the left. On both, the values are numbered by the digit they sign, from 0 on the left
to 15 on the right. To sign the digit 5, the signer reveals the value hashed 5 times on the
first chain, and the value hashed 10 times on the second, which line up in the same column. Anyone
can hash on from the first towards the right, so it says the digit is at least 5. Anyone can hash
on from the second towards the left, so it says the digit is at most 5.%%

A forger can still hash forwards along either chain. On the first chain that makes the digit
larger, and on the second it makes it smaller. So the first chain signs "at least 5", the second
signs "at most 5", and together they sign exactly 5. To change the digit either way, a forger would
have to hash backwards along one of the chains, which is reversing the hash again.

## What a key holds

A 256-bit digest is 64 such digits, so a key has 64 pairs of chains, 128 chains in all. The private
key is their 128 secrets, and the public key their 128 ends. A signature reveals one value from
each chain. Each of these is 128 values of 32 bytes, 4 KB. Lamport's scheme needs 256 pairs of
secrets for the same digest, so its keys are 16 KB, and its signatures 8 KB. Pairs of chains
already halve the signature, and quarter the keys.

## Sum digits

We can use a clever trick based on sum digits to improve on this.

Instead of adding a second chain for each digit, we add up the message's digits to obtain a sum,
split that sum into base 16 digits, and sign each of those sum digits on a reverse chain
(in a similar way to signing the reverse chain for each pair, above).

!!! note "Naming"
    The literature calls the sum here a 'checksum'.

Here's a message of just
four digits: 5, 12, 0 and 9. Their sum is 26, which is 1 × 16 + 10, the digits 1 and 10:

%%winternitz-checksum.svg|Six chains of sixteen values, each numbered by digit from 0 on the left
to 15 on the right. Four are the message's, hashed from left to right, with the signed digits 5,
12, 0 and 9. Two are the sum digits, hashed from right to left like the second chain of a pair,
with their public keys at 0 on the left. Their signed digits are 1 and 10, for a sum of 26.%%

Now let's consider what a forger can do with these chains.
On the message's chains, hashing forwards raises a digit, and
every digit raised makes the sum larger. On the sum digit reverse chains, hashing forwards lowers
a digit, which only makes the sum smaller. To match a larger sum, they would have to raise at
least one of the sum digits, which means hashing backwards along its chain.

Suppose a forger raises the first digit from 5 to 12. The sum becomes 33, which is 2 × 16 + 1, the
digits 2 and 1:

%%winternitz-checksum-forgery.svg|The same six chains. A forger raises the first message digit from
5 to 12 by hashing forwards, which is easy. That makes the sum 33, whose digits are 2 and 1. The
second sum digit goes down from 10 to 1, which on its reverse chain is hashing forwards, and
easy. But its first digit goes up from 1 to 2, which means hashing backwards: reversing the hash.%%

Not every sum digit goes up. Here the last one goes down, from 10 to 1, and the forger
can do that. But a larger number can't have every digit as small as before, so at least one must
go up, here the first, from 1 to 2. One chain the forger can't follow is enough to stop them.

Raising other digits of the message as well doesn't help, since each one only makes the sum larger
still.

For a 64-digit message, the sum is at most 64 × 15 = 960, which fits in three base-16 digits, so
the sum needs only three chains, in place of 64.

That makes 67 chains in all, and a signature of 67 values, about 2 KB, a quarter of Lamport's. The
price is more hashing: generating the key computes every chain to its end, a thousand hashes, and
signing and verifying share that between them. The idea comes to us through Ralph Merkle's paper
"A Certified Digital Signature", finished in December 1979, which says that Winternitz, of
Stanford's mathematics department, suggested it "shortly before publication".[^merkle] The same chains,
with these same numbers, are at the heart of SLH-DSA.

!!! note "SLH-DSA turns this around"
    SLH-DSA signs 960 minus the sum, on ordinary forward chains.
    The mechanism is essentially the same, though.

# Only once

The catch, with both of these schemes, is that a key can sign only one message.

Take Lamport's scheme first. A second message digest differs in about half its bits, and at each of
those its signature reveals the other secret of the pair. There, a forger holds both secrets, and can
sign either bit. They need only try messages until digest bits match at the positions still fixed.
Each signature halves the number of those: about 128 remain after two signatures, but only about 32
after four, and trying 2<sup>32</sup> messages by brute force takes under an hour on one core of an
ordinary computer.

So a second signature doesn't give a Lamport key away at once. It erodes it, gradually at first. (The
standard we'll get to later in this series relies on a signature that wears down gradually like this.)

With Winternitz's chains, a second signature does much more damage. Each chain now has two revealed
values, and a forger can hash forwards from whichever is further back. That lets them sign many more
digits on each chain, and puts finding a message they can sign within reach of a determined attacker.

So the rule is strict: a key signs one message, and is then thrown away. That makes these *one-time*
signatures. Keeping that rule, while signing more than one message, is what the rest of this series
is about.

# Why this matters now

In 1994, Peter Shor showed that a quantum computer could factor numbers, and compute discrete
logarithms, efficiently. Every RSA and elliptic-curve signature we rely on falls to a large enough
quantum computer.

Hash functions fare far better. The best known quantum attack on a hash, Grover's search, only
speeds up trying inputs, from about 2<sup>256</sup> tries to about 2<sup>128</sup>, and it's known
that no quantum algorithm can do fundamentally better at search.[^search] A 256-bit hash keeps about 128
bits of security against a quantum computer, which is still more than enough.

So a signature that rests on nothing but a hash function is about the safest bet we have. The
scheme Lamport thought up over coffee, half a century ago, is the most conservative choice there
is, and it's the foundation of SLH-DSA, the hash-based signature standard NIST published in 2024.[^slh-dsa]

# Next

A key that signs only once isn't much use on its own. The next post,
[Merkle Trees: One Key for Many Signatures](/24/merkle-trees-one-key-for-many-signatures/), is about
how Ralph Merkle turned one-time keys into a single public key for many messages, by hashing them
together in a tree.

[Discussion on Hacker News](https://news.ycombinator.com/item?id=50904975).

[^lamport]: Whitfield Diffie and Martin Hellman,
    [New Directions in Cryptography](https://www-ee.stanford.edu/~hellman/publications/24.pdf) (1976),
    pages 650-651. The story of the coffee house is from Lamport's note on
    [his 1979 report](https://www.microsoft.com/en-us/research/publication/constructing-digital-signatures-one-way-function/).

[^merkle]: Ralph Merkle,
    [A Certified Digital Signature](https://www.ralphmerkle.com/papers/Certified1979.pdf), written in
    1979 and published at Crypto '89.

[^search]: Charles Bennett, Ethan Bernstein, Gilles Brassard and Umesh Vazirani,
    [Strengths and Weaknesses of Quantum Computing](https://arxiv.org/abs/quant-ph/9701001) (1997).
    The proof is for search that treats the function as a black box.

[^slh-dsa]: NIST FIPS 205,
    [Stateless Hash-Based Digital Signature Standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf)
    (2024).
