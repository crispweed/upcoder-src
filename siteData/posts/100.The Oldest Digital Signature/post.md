Almost every digital signature in use today rests on a problem from number theory: factoring large
numbers for RSA, or discrete logarithms on an elliptic curve for ECDSA and Ed25519. A large enough
quantum computer would solve both.

There is another kind of signature, which needs nothing but a hash function. It is also the oldest.
Around 1975, Whitfield Diffie described the problem of a digital signature to Leslie Lamport, at a
coffee house in Berkeley, and Lamport immediately proposed a solution. He later wrote that it "was
the first digital signature algorithm". Half a century on, a descendant of that idea, SLH-DSA, is
the signature standard we trust most to survive quantum computers.

This is the first of a short series of posts on how that works, starting here with Lamport's
scheme.

<!-- more -->

# A one-way function

All we need is a cryptographic hash function, such as SHA-256. It takes input of any length and
gives a fixed-size output, 32 bytes for SHA-256, and it's easy to compute in one direction only.
Given an output, nobody knows a way to find an input that hashes to it, short of trying inputs
until one fits. With 2<sup>256</sup> possible outputs, that's hopeless.

That's the property a signature can be built on: anyone can check that a value hashes to a given
output, but only whoever chose the input can show one.

# Signing one bit

Start with a message of just one bit. The signer picks two random 32-byte secrets, one for 0 and one
for 1, and keeps them as the private key. The public key is their two hashes.

To sign 0, the signer reveals the secret for 0. Anyone can hash it and see that it matches the
public key's first half. To sign 1, the signer reveals the secret for 1 instead.

To change the signed bit, a forger would need the other secret. All they have of it is its hash, so
they would have to find an input that hashes to that, which is exactly what the hash function
makes infeasible. Any input with that hash would do, not just the signer's secret, but finding any
at all is the hard part.

# Signing a message

To sign more than one bit, use a pair of secrets for each. Lamport's scheme appears in Diffie and
Hellman's "New Directions in Cryptography" (1976), the paper that brought public-key cryptography
into the open, in just this form: a pair of secrets for each bit of the message, with their images
under a one-way function published. They note that "the receiver is incapable of forging a change
in even one bit".

Signing the message's own bits directly makes the keys as long as the message, so in practice we
sign a hash of it instead. Hash the message with SHA-256, and sign the 256 bits of its digest, with
256 pairs of secrets:

%%lamport-signature.svg|The first eight of the 256 positions of a Lamport key. Each position has
two secrets, one for 0 and one for 1, and the public key is the hash of each. The digest's bits are
1 0 1 1 0 0 1 0, and for each position the signature reveals the secret for that bit, which is
the secret for 1 at positions 1, 3, 4 and 7, and the secret for 0 at the others.%%

The verifier hashes the message, and for each bit of the digest, hashes the revealed secret and
compares it with the matching half of the public key. In Python, the whole scheme fits on a page:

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

Hashing first means that the signature now also relies on nobody being able to find two messages
with the same digest. If someone could, they could get the signer to sign one and pass the
signature off on the other. That's a second property of the hash function, but SHA-256 is believed
to have it too.

The cost is size. The public key is 512 hashes, which is 16 KB, and a signature is 256 secrets,
which is 8 KB. An Ed25519 public key is 32 bytes, and its signature 64 bytes.

# Why forging means reversing the hash

Suppose a forger has seen a signature, and wants to sign a different message. Its digest will
differ from the signed one in about half its bits, and at every one of them the forger needs the
secret that wasn't revealed. All they have of it is its hash in the public key.

The forger could instead search for a message whose digest matches the signed one in every bit, but
that means finding two messages with the same digest. So either way, forging means breaking the
hash function, and nothing else. There's no number theory, and no mathematical structure for an
attacker to work on.

# Only once

The catch is that each key pair can sign only one message. Every signature reveals half the private
key, and a second signature reveals more.

Two messages' digests differ in about half their bits. At each of those positions, the two
signatures between them reveal both secrets, so a forger can sign either bit there. Only where the
digests agree is a bit still fixed:

%%lamport-two-signatures.svg|The same eight positions after signing two messages, with digests
1 0 1 1 0 0 1 0 and 1 1 0 1 0 1 1 1. The digests differ at positions 2, 3, 6 and 8, where both
secrets have now been revealed, so a forger can sign either bit there. They agree at positions 1,
4, 5 and 7, where only one secret is known, so a forged digest must have the same bit there.%%

A forger can now try messages until one's digest matches at the fixed positions only. After two
signatures that's about 128 positions, so about 2<sup>128</sup> tries, which is still far out of
reach, but the margin has halved. Each further signature halves the number of fixed positions
again: after three signatures about 64 remain, and after four about 32. Trying 2<sup>32</sup>
messages takes under an hour on one core of an ordinary computer, even in Python.

So the rule is strict: a Lamport key signs one message, and is then thrown away. That makes it a
*one-time* signature. Keeping that rule, while signing more than one message, is what the rest of
this series is about.

The way security wears down is worth remembering, though. A second signature doesn't give the key
away at once. It erodes it, gradually at first. The standard we'll get to at the end of this series
relies on that.

# Smaller signatures with hash chains

In 1979, Robert Winternitz found a way to make one-time signatures much smaller. Rather than sign
one bit with each secret, sign several, using a chain of hashes.

Take 4 bits at a time, a digit from 0 to 15. The signer picks a secret and hashes it 15 times in a
row. The end of that chain goes in the public key. To sign the digit 5, the signer reveals the
secret hashed 5 times. The verifier hashes that 10 more times, and checks that it reaches the end
of the chain in the public key:

%%winternitz-chain.svg|A chain of sixteen values, from the secret at position 0 to the public key
at position 15, each the hash of the one before. To sign the digit 5, the signer hashes the secret
5 times and reveals the result. The verifier hashes it 10 more times, and checks that it arrives
at the public key.%%

A 256-bit digest is 64 such digits, so 64 chains do the work of 256 pairs, with one 32-byte value
revealed for each.

There's a weakness, though. Anyone can hash forwards along a chain. From the signature for the
digit 5, a forger can work out the signature for 6, or any higher digit, without the secret. So the
signer also signs a checksum: the sum of 15 minus each digit, in three more chains. Raising any
digit of the message lowers the checksum, and lowering a digit of the checksum would mean hashing
backwards along its chain, which is reversing the hash again.

That makes 67 chains in all, and a signature of 67 values, about 2 KB, a quarter of Lamport's. The
price is more hashing: generating the key computes every chain to its end, a thousand hashes, and
signing and verifying share that between them. The idea comes to us through Ralph Merkle's paper
"A Certified Digital Signature", finished in December 1979, which says that Winternitz, of
Stanford's mathematics department, suggested it "shortly before publication". The same chains,
with these same numbers, are at the heart of SLH-DSA.

# Why this matters now

In 1994, Peter Shor showed that a quantum computer could factor numbers, and compute discrete
logarithms, efficiently. Every RSA and elliptic-curve signature we rely on falls to a large enough
quantum computer.

Hash functions fare far better. The best known quantum attack on a hash, Grover's search, only
speeds up trying inputs, from about 2<sup>256</sup> tries to about 2<sup>128</sup>, and it's known
that no quantum algorithm can do fundamentally better at search. A 256-bit hash keeps about 128
bits of security against a quantum computer, which is still more than enough.

So a signature that rests on nothing but a hash function is about the safest bet we have. The
scheme Lamport thought up over coffee, half a century ago, is the most conservative choice there
is, and it's the foundation of SLH-DSA, the hash-based signature standard NIST published in 2024.

But a key that signs only once isn't much use on its own. The next post is about how Merkle turned
one-time keys into a single public key for many messages: by hashing them together in a tree.
