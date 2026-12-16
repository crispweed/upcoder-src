The [first post in this series](/23/the-oldest-digital-signature/) built a digital signature out of
nothing but a hash function: Lamport's scheme, made smaller with Winternitz's hash chains. Forging
one means reversing the hash. But each key can sign only one message.

In 1979, Ralph Merkle found a way around that. Many one-time keys are hashed together, in pairs,
level by level, until a single hash is left. That one hash is the public key, and it can stand
for every one-time key beneath it.

This post is about how that works, and about the catch that comes with it.

<!-- more -->

!!! note "About this series"
    I asked Claude about setting up robust digital signatures, after recent rumours of crypto breaks.

    The suggested setup is built around 'hash based signatures', which I found interesting.
    These posts follow me, working through and trying to understand the different parts of the setup.

    I'm using Claude a lot while drafting the blog posts, but with heavy editing to get something that actually makes sense and seems clear to me. This approach seems to work really well as a way to understand the subject better myself, but also get something out there that can be useful for other people.

# Where we left off

A one-time key, from the last post, is a set of secrets and their hashes. The secrets are the
private key, and the hashes are the public key. Signing reveals some of the secrets, chosen by the
digest of the message, and anyone can check them by hashing them.

Signing a second message with the same key reveals more secrets, and wears the key's security
down. So each key signs once, and is then thrown away.

# A list of public keys

The obvious way to sign more than one message is to make many one-time keys, and publish all of
their public keys. A thousand Lamport keys would be a list of 16 MB. With Winternitz chains it would
be about 2 MB. Either way, everyone who wants to check our signatures needs the whole list, and when the
keys run out we have to publish a new one, and convince everyone it's really ours.

We want something closer to what RSA or Ed25519 give us: one short public key, published once, that
covers every signature.

# Hashing the keys together

Merkle's answer is a tree of hashes.

Make eight one-time keys, say. Hash each one's public key down to a single 32-byte value: these are
the *leaves* of the tree. Then hash the leaves together in pairs, giving four values, hash those in
pairs, giving two, and hash those, giving one. That last value is the *root*, and the root is the
public key:

%%merkle-tree.svg|A binary tree, built from the bottom up. Along the bottom are eight one-time public
keys, numbered 0 to 7. Each is hashed to a leaf. Pairs of leaves are hashed together to give four
nodes, pairs of those give two, and those two give the root at the top, which is the public
key.%%

The root depends on every one-time public key below it. Change any of them, and the leaf above it
changes, and so does every node on the way up to the root.

With 8 leaves, the tree has 3 levels above them. With 2<sup>20</sup> leaves, about a million, it
has 20 levels, and the public key is still a single 32-byte hash.

# What a signature carries

To sign a message, the signer picks a one-time key that hasn't been used, say key 5, and signs with
it, just as in the last post. The verifier can check that signature against key 5's one-time public
key, but has to be convinced that this one-time public key really is part of the tree whose root is
the public key.

So the signature also carries the *authentication path*: the hashes the verifier needs, but can't
compute, on the way up from key 5's leaf to the root. At each level that is the other node of the
pair, the one the verifier's node is hashed with:

%%merkle-path.svg|The same tree, as a verifier sees it when checking a signature made with key 5.
Key 5's one-time public key comes with the signature. The verifier hashes it to get its leaf. The
signature also carries three hashes, the authentication path: leaf 4, the node above leaves 6 and 7,
and the node above leaves 0 to 3. Hashing the leaf with leaf 4 gives the node above leaves 4 and 5.
Hashing that with the node above 6 and 7 gives the node above 4 to 7. Hashing that with the node
above 0 to 3 gives the root, which the verifier compares with the public key. The rest of the tree
isn't needed.%%

A signature is then:

- the index of the one-time key used, here 5;
- the one-time signature of the message;
- that key's one-time public key;
- the authentication path, one hash for each level of the tree.

The verifier checks the one-time signature against the one-time public key, as before. Then they
hash the one-time public key to get its leaf, and climb: hash the leaf with the first hash of the
path, then the result with the next, and so on up to the top. If they arrive at the public key, the
signature is good.

The index tells the verifier which side to put each hash on. Key 5 is 101 in binary. Reading from
the last bit, 1 says that key 5's leaf is the right-hand one of its pair, so leaf 4 goes on the
left. The next bit, 0, says that the node we've computed is on the left, and so on.

# Forging still means breaking the hash

A forger has a public key, and some signatures. To sign a new message, they could forge a one-time
signature for one of the one-time keys in the tree. That means reversing the hash, as in the last
post.

Or they could make a one-time key of their own, for which they know the secrets, and find a path
from it to the same root. But their leaf is different from every leaf in the tree, and the climb
ends at the same root. So somewhere on the way up, two different inputs must have given the same
hash. Finding two such inputs is finding a *collision*, which is just what a good hash function
rules out.

So, again, there's no mathematical structure to attack. A forger has to break the hash function.

!!! note "Addresses"
    Real schemes, such as XMSS and SLH-DSA, go a step further. Each hash also takes an *address*,
    which says where in the tree it's computed, along with a public seed that's different for each
    key. So the same input gives different hashes at different positions. A collision found
    somewhere else is then no use to a forger. They would need an input that hashes to one
    particular value, at one particular position. These schemes are designed to stay secure even if
    collisions in the hash function can be found.

# In code

Here is the tree, added to the Lamport code from the last post:

```python
def Leaf(one_time_public_key):
    return H(b"".join(h0 + h1 for h0, h1 in one_time_public_key))

def TreeLevels(leaves):
    levels = [leaves]
    while len(levels[-1]) > 1:
        level = levels[-1]
        levels.append([H(level[i] + level[i + 1]) for i in range(0, len(level), 2)])
    return levels

def AuthPath(levels, index):
    path = []
    for level in levels[:-1]:
        path.append(level[index ^ 1])
        index //= 2
    return path

def RootFromPath(leaf, index, path):
    node = leaf
    for sibling in path:
        node = H(node + sibling) if index % 2 == 0 else H(sibling + node)
        index //= 2
    return node

class TreeSigner:
    def __init__(self, height):
        self.keys = [KeyGen() for _ in range(2 ** height)]
        self.levels = TreeLevels([Leaf(public_key) for _, public_key in self.keys])
        self.public_key = self.levels[-1][0]
        self.next_index = 0

    def sign(self, message):
        index = self.next_index
        assert index < len(self.keys), "every one-time key is used"
        self.next_index += 1
        private_key, public_key = self.keys[index]
        return index, Sign(private_key, message), public_key, AuthPath(self.levels, index)

def VerifyTree(root, message, signature):
    index, one_time_signature, one_time_public_key, path = signature
    return (Verify(one_time_public_key, message, one_time_signature)
            and RootFromPath(Leaf(one_time_public_key), index, path) == root)
```

`index ^ 1` flips the last bit of the index, which gives the other node of the pair.

A tree of 2<sup>10</sup> Lamport keys, 1,024 signatures' worth, takes under half a second to make
in Python.

# Sizes

With Lamport keys, a signature carries 8 KB of one-time signature and 16 KB of one-time public key.
That's large, but Winternitz chains do much better here, for a reason we skipped over in the last
post.

A Winternitz signature reveals one value on each chain. The verifier hashes each value on, to the
end of its chain. With Lamport, they then compare the results with the public key. Here, they *are*
the public key, so the signature doesn't need to carry it. In a tree, the leaf is a hash of the
chains' ends, and the verifier gets the leaf straight from the one-time signature.

So, with Winternitz chains and a tree of 2<sup>20</sup> keys, a signature is:

- the one-time signature: 67 values of 32 bytes, 2,144 bytes;
- the authentication path: 20 hashes, 640 bytes;
- the index: a few bytes.

That's under 3 KB for each of about a million signatures, against a public key of 32 bytes. That's
still far larger than Ed25519's 64-byte signatures, but it's usable.

The private key can be small too. Merkle's paper points out that the one-time keys' secrets needn't
be stored: they can be generated pseudo-randomly from a single secret seed, whenever they're needed.

# The cost of the tree

The public key is the root, and the root depends on every leaf. So making the key means making
every one-time key and hashing it. With Winternitz chains, each one-time key takes about a thousand
hashes, so a tree of 2<sup>20</sup> keys takes about a billion. That's about ten minutes on one core
in Python, and a minute or so in native code, using all the cores of an ordinary desktop computer.

That is a cost paid once, when the key is made. Signing needs the authentication path, but the
signer can keep the tree's upper levels, or regenerate paths as needed: Merkle's paper gives an
algorithm for working through them in order with little memory.

But a tree can't be made arbitrarily large. Each level doubles the work of making it, and a tree
of 2<sup>64</sup> leaves can never be computed in full. Keep that in mind for the next post.

# The catch: remembering

Look again at `TreeSigner`. Its `next_index` is the one thing in it that changes. It's the signer's
*state*, and everything rests on it. If the signer ever signs two different messages with the same
index, they've used a one-time key twice.

With Winternitz chains, that's worse than it was for Lamport's pairs. A forger who has seen two
signatures can start each chain from whichever of its two revealed values is further back. They
can then sign any message whose digits, and sum digits, can all be reached by hashing forwards
from there. For random messages, that typically leaves a forger
somewhere between 2<sup>40</sup> and 2<sup>60</sup> messages to try, within reach of a determined
attacker. A third signature brings it down to around 2<sup>34</sup>.

In the code it's a counter in memory. In practice, it has to be stored somewhere safe, and the new
value written before each signature leaves the signer, so that a crash can't roll it back. And
there are more ways to roll it back than a crash:

- **Restoring a backup.** A backup of the private key includes the counter as it was when the
  backup was made. Restore it, and every index used since then is used again.
- **Copies.** Run the same key on two servers, for capacity or as a standby, and both will start
  from the same index.
- **Virtual machine snapshots.** Revert a virtual machine to an earlier snapshot, and its counter
  goes back too.

None of these is a problem for RSA or Ed25519, whose private keys don't change. Here, each is a
quiet way to break the key.

Schemes of this kind are called *stateful*, and two are standardised: XMSS (RFC 8391, 2018) and
LMS (RFC 8554, 2019). NIST approves both, in SP 800-208 (2020), but only for keys generated and
used inside hardware modules that don't allow the private key to be exported. That rules out the
mistakes above, but it also rules out backups. They're used where a signer is a small, carefully
run system that signs rarely, such as for signing firmware.

For a key that has to be backed up, or used from more than one place, the state is a liability.

# Next

The next post is about SPHINCS+, standardised by NIST as SLH-DSA, which does without the state. It
uses a tree so large it can't be computed, a way of choosing a leaf without remembering anything,
and a few-time signature at the bottom that makes an occasional repeat harmless.
(To catch it when it comes out you could follow my [RSS Feed](/feed).)
