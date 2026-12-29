package org.nextcolor.nolostexperience.forge;

import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.living.LivingExperienceDropEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod("nolostexperience")
public final class ForgeMod {
    private final ForgeCompat compat;

    public ForgeMod() {
        NetworkCompat.allowClientsWithoutMod();
        compat = new ForgeCompat(LivingExperienceDropEvent.class);
        MinecraftForge.EVENT_BUS.register(this);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public void onExperienceDrop(LivingExperienceDropEvent event) {
        event.setDroppedExperience(ExperienceHelper.experience(compat, event, event.getDroppedExperience()));
    }
}
