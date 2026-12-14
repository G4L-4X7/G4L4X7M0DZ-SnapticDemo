const mainMod = Process.getModuleByName("snaptic.exe");

let flyEnabled = false;
let moonGravity = false;
let speedMult = 1.0;
let teleportRequested = false;
let targetPos = { x: 0, y: 0, z: 0 };

let playerStruct: NativePointer | null = null;
let lastPos = { x: 0, y: 0, z: 0 };
let seenObjects = new Map<string, { x: number; y: number; z: number }>();
let frameCount = 0;

const matches = Memory.scanSync(mainMod.base, mainMod.size, "0F 11 93 98 03 00 00");

if (matches.length === 0) {
    console.log("[Error] Could not find movups [rbx+398], xmm2 signature!");
} else {
    const hookAddr = matches[0].address;
    console.log(`[Frida] Hooked movups [rbx+398], xmm2 at: ${hookAddr}`);

    const xmmBuf = Memory.alloc(16);

    Interceptor.attach(hookAddr, {
        onEnter(args) {
            const ctx = this.context as X64CpuContext;
            const rbx = ctx.rbx;
            if (!rbx || rbx.isNull()) return;

            xmmBuf.writeByteArray(ctx.xmm2);
            let curX = xmmBuf.add(4).readFloat();
            let curY = xmmBuf.add(8).readFloat();
            let curZ = xmmBuf.add(12).readFloat();

            if (playerStruct === null) {
                const key = rbx.toString();
                const prev = seenObjects.get(key);
                if (prev) {
                    const moved = Math.abs(curX - prev.x) + Math.abs(curY - prev.y) + Math.abs(curZ - prev.z);
                    if (moved > 0.002 && moved < 10.0) {
                        playerStruct = rbx;
                        lastPos = { x: curX, y: curY, z: curZ };
                        console.log(`[Frida] Locked onto Player struct: ${playerStruct}`);
                    }
                }
                seenObjects.set(key, { x: curX, y: curY, z: curZ });
                if (playerStruct === null) return;
            }

            if (!rbx.equals(playerStruct)) return;

            if (teleportRequested) {
                curX = targetPos.x;
                curY = targetPos.y;
                curZ = targetPos.z;
                teleportRequested = false;
            } else {
                if (flyEnabled) {
                    const dy = curY - lastPos.y;
                    if (dy > 0.005) {
                        curY = lastPos.y + 0.22;
                    } else {
                        curY = lastPos.y;
                    }
                } else if (moonGravity) {
                    const dy = curY - lastPos.y;
                    if (dy < 0) {
                        curY = lastPos.y + dy * 0.3;
                    }
                }

                if (speedMult !== 1.0) {
                    const dx = curX - lastPos.x;
                    const dz = curZ - lastPos.z;
                    if (Math.abs(dx) < 5.0 && Math.abs(dz) < 5.0) {
                        curX = curX + dx * (speedMult - 1.0);
                        curZ = curZ + dz * (speedMult - 1.0);
                    }
                }
            }

            xmmBuf.add(4).writeFloat(curX);
            xmmBuf.add(8).writeFloat(curY);
            xmmBuf.add(12).writeFloat(curZ);
            ctx.xmm2 = xmmBuf.readByteArray(16)!;

            lastPos = { x: curX, y: curY, z: curZ };

            frameCount++;
            if (frameCount % 5 === 0) {
                send({
                    type: "coords",
                    x: curX.toFixed(2),
                    y: curY.toFixed(2),
                    z: curZ.toFixed(2)
                });
            }
        }
    });
}

rpc.exports = {
    setSpeed(mult: number) { speedMult = mult; },
    setFly(enabled: boolean) { flyEnabled = enabled; },
    setMoonGravity(enabled: boolean) { moonGravity = enabled; },
    resetPlayerLock() {
        playerStruct = null;
        seenObjects.clear();
    },
    teleport(x: number, y: number, z: number) {
        targetPos = { x, y, z };
        teleportRequested = true;
    }
};
