[The first post](/23/the-oldest-digital-signature/) in
[this series](/series/4/hash-based-signatures/) built a digital signature out of nothing but a hash
function. But each key can sign only one message.

In 1979 Ralph Merkle found a neat way around that. *Merkle trees* give us a single, short public key for
a million signatures, or more.

<!-- more -->

!!! note "About this series"
    I'm exploring an approach to robust digital signatures, with help from Claude, after recent rumours of crypto breaks.
    It's built around 'hash based signatures', which I found interesting, and these posts follow me working through the details and trying to understand them.

    I'm also using Claude to draft the posts, with a lot of reworking and editing to get to something that communicates the subject well and reads cleanly.
    (I think this works out really well. It helps me understand the subject better myself, and the posts end up much better than either Claude or I would have written alone.)

# One key for many messages

If a key can sign only one message, the obvious answer is to make lots of keys, and publish all of
their public keys. But with the one-time keys from the last post, a thousand public keys is a list of
at least 2 MB, and everyone who wants to check our signatures needs the whole list.

Merkle's answer is to hash the list down to a single value, with a tree.[^merkle] Each one-time public key is
hashed to give a *leaf*, a single 32-byte value that stands in for it. The leaves are hashed together in
pairs, then the results in pairs, and so on, until a single hash is left, the *root*:

%%merkle-tree.svg|A binary tree, built from the bottom up. Along the bottom are eight one-time public
keys, numbered 0 to 7. Each is hashed to a leaf with the same number. Pairs of leaves are hashed together to give four
nodes, pairs of those give two, and those two give the root at the top, which is the public
key.%%

The root is our public key, and all we publish. It's 32 bytes, however many one-time keys there are
below it.

# Signing with the tree

To sign a message, the signer takes a one-time key that hasn't been used, say key 5, and signs with
it as before. The signature includes key 5's one-time public key, so anyone can check that part. They
can also hash that public key, to get leaf 5. What they still need is proof that leaf 5 belongs to the
tree.

The signer doesn't have to send the whole tree for that, just one hash for each level. These are
called the *authentication path*:

%%merkle-path.svg|The same tree, as a verifier sees it when checking a signature made with key 5.
Key 5's one-time public key comes with the signature. The verifier hashes it to get leaf 5. The
signature also carries three hashes, the authentication path: leaf 4, the node above leaves 6 and 7,
and the node above leaves 0 to 3. Hashing leaf 5 with leaf 4 gives the node above leaves 4 and 5.
Hashing that with the node above 6 and 7 gives the node above 4 to 7. Hashing that with the node
above 0 to 3 gives the root, which the verifier compares with the public key. The rest of the tree
isn't needed.%%

The verifier starts from leaf 5, and hashes it with each of these in turn, climbing to the top.
If they arrive at the root, leaf 5 is in the tree, so key 5 is one of ours.

A forger could make a one-time key of their own, but to get it accepted they would need a path from its
leaf to the same root. That means finding two different inputs with the same hash, which is just what a
good hash function rules out. So we still depend on nothing but the hash.

# A million signatures

Each level we add doubles the number of one-time keys, but adds only one hash to the signature. With
20 levels, we have about a million keys.

Winternitz's chains work particularly well here. The verifier hashes each value in the signature on to
the end of its chain, and those ends are the one-time public key. So the signature doesn't need to
include that key separately. That leaves 2,144 bytes for the one-time signature, and 640 for the path:
under 3 KB in all.

The private key can be tiny. The one-time keys don't have to be stored, since they can all be generated
from a single secret seed, whenever they're needed.

The signer does have to build the whole tree once, to find out its root. For a million keys, that's
about a billion hashes, which takes a minute or so on an ordinary desktop computer.

This all looks pretty good. So what's the catch?

# The catch

The signer has to remember which keys are used.

That sounds easy enough. Use the keys in order, and keep a counter. But the counter must never go
back, and there are some very ordinary ways for that to happen:

- **Restoring a backup.** The counter goes back to where it was when the backup was made, and every
  key used since then gets used again.
- **Running two copies.** Put the same key on two servers, and both use the same one-time keys.
- **Reverting a virtual machine** to an earlier snapshot. The counter is reverted too.

Nothing goes visibly wrong when this happens. The signatures are all still valid. But two different
messages have been signed with the same one-time key. As we saw in the last post, with Winternitz's
chains that's enough to put forgery within reach of a determined attacker.

Compare this with RSA or Ed25519. There, the private key is just a fixed piece of data. We can back it
up, restore it, or copy it to another server, and it goes on working safely. Here, the counter is
effectively part of the private key, and it changes with every signature. So any copy of the key is
out of date as soon as we sign something else, and dangerous to use.

!!! note "Stateful signatures"
    Schemes like this are called *stateful*. Two are standardised, XMSS and LMS, and they are used for
    jobs such as signing firmware. NIST currently approves them only inside hardware modules that don't
    let the private key out, which prevents these mistakes, but also prevents ordinary backups.[^stateful]

# Can we get rid of the counter?

What if the signer didn't keep count, and just picked a one-time key at random each time?

With a million keys, it's tempting to think that a repeat is unlikely. But this is the birthday
problem: in a room of just 23 people, there are probably two who share a birthday. With a million
keys, there has probably been a repeat after only about 1,200 signatures.

So we need a bigger tree. How much bigger? The signatures don't grow much, but remember that the signer
has to build the whole tree to find its root, and each level doubles the work:

- 2<sup>20</sup> keys take a minute or so, and a repeat is likely after about 1,200 signatures.
- 2<sup>40</sup> keys take a couple of years, and a repeat is likely after about 1.2 million.
- 2<sup>64</sup> keys take tens of millions of years, and a repeat is likely after about 5 billion.

Even the last of these only makes a repeat rare, rather than impossible. And one repeat is enough to
be dangerous.

So a tree that is big enough to be safe without a counter is far too big to build. But without
building it, how can we know its root? And without its root, we have no public key.

# Next

That's the puzzle for the next post: **how do you publish the root of a tree that's too big to ever
build?**

SLH-DSA, the hash-based signature standard NIST published in 2024,[^slh-dsa] does exactly that.

(To catch the next post when it comes out, you could follow my [RSS Feed](/feed).)

[^merkle]: Ralph Merkle,
    [A Certified Digital Signature](https://www.ralphmerkle.com/papers/Certified1979.pdf), written in
    1979 and published at Crypto '89. The authentication path, and generating all the one-time keys
    from a single seed, are in there too.

[^stateful]: NIST SP 800-208,
    [Recommendation for Stateful Hash-Based Signature Schemes](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-208.pdf)
    (2020). XMSS is specified in [RFC 8391](https://www.rfc-editor.org/rfc/rfc8391), and LMS in
    [RFC 8554](https://www.rfc-editor.org/rfc/rfc8554).

[^slh-dsa]: NIST FIPS 205,
    [Stateless Hash-Based Digital Signature Standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf)
    (2024).
