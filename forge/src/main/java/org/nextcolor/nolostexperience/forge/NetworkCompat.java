package org.nextcolor.nolostexperience.forge;

import net.minecraftforge.fml.ExtensionPoint;
import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.network.FMLNetworkConstants;
import org.apache.commons.lang3.tuple.Pair;

final class NetworkCompat {
    // work around earlier versions of Forge
    // that require you to specify server-only mods
    // in the DISPLAYTEST extension point
    private NetworkCompat() {
    }

    static void allowClientsWithoutMod() {
        try {
            Class.forName("net.minecraftforge.fml.ExtensionPoint", false, NetworkCompat.class.getClassLoader());
        } catch (ClassNotFoundException ignored) {
            return;
        }
        register();
    }

    private static void register() {
        ModLoadingContext.get().registerExtensionPoint(
            ExtensionPoint.DISPLAYTEST,
            () -> Pair.of(() -> FMLNetworkConstants.IGNORESERVERONLY, (version, server) -> true)
        );
    }
}
