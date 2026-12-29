package org.nextcolor.nolostexperience.forge;

import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.living.LivingExperienceDropEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.event.FMLInitializationEvent;
import net.minecraftforge.fml.common.eventhandler.EventPriority;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;

@Mod(
    modid = "nolostexperience",
    name = "NoLostExperience",
    version = "1.0.0+legacy",
    useMetadata = true,
    acceptedMinecraftVersions = "[1.8,1.12.2]",
    acceptableRemoteVersions = "*",
    serverSideOnly = true
)
public final class LegacyForgeMod {
    private ForgeCompat compat;

    @Mod.EventHandler
    public void initialize(FMLInitializationEvent event) {
        compat = new ForgeCompat(LivingExperienceDropEvent.class);
        MinecraftForge.EVENT_BUS.register(this);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public void onExperienceDrop(LivingExperienceDropEvent event) {
        event.setDroppedExperience(ExperienceHelper.experience(compat, event, event.getDroppedExperience()));
    }
}
