// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

contract CommitRevealAMM {
    struct Commit {
        bytes32 h;
        address owner;
        uint64 blk;
    }

    Commit[] public commits;
    uint256 public next;
    uint256 public price = 100;
    mapping(address => int256) public balance;

    event Committed(uint256 indexed id, address indexed owner, bytes puzzle);
    event Executed(uint256 indexed id, bool ok);

    function commit(bytes32 h, bytes calldata puzzle) external returns (uint256 id) {
        id = commits.length;
        commits.push(Commit(h, msg.sender, uint64(block.number)));
        emit Committed(id, msg.sender, puzzle);
    }

    function reveal(bool isBuy, uint256 amount, uint256 limit, bytes32 salt) external {
        Commit memory c = commits[next];
        require(block.number > c.blk, "terlalu dini");
        require(keccak256(abi.encode(isBuy, amount, limit, salt)) == c.h, "hash");
        bool ok = _swap(c.owner, isBuy, amount, limit);
        emit Executed(next, ok);
        next++;
    }

    function _swap(address who, bool isBuy, uint256 amount, uint256 limit) internal returns (bool) {
        if (isBuy) {
            if (price > limit) return false;
            uint256 cost = amount * price + amount * (amount - 1) / 2;
            price += amount;
            balance[who] -= int256(cost);
        } else {
            if (price < amount || price - 1 < limit) return false;
            uint256 gain = amount * price - amount * (amount + 1) / 2;
            price -= amount;
            balance[who] += int256(gain);
        }
        return true;
    }
}
