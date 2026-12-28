package org.nextcolor.nolostexperience.mixin;

import net.minecraft.world.entity.player.Player;
import org.nextcolor.nolostexperience.Experience;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Player.class)
abstract class PlayerMixin {
    @Inject(
        // Fabric and NeoForge use different names for the XP drop method.
        method = {"getExperienceReward", "getBaseExperienceReward"},
        // Inject after vanilla's keepInventory and spectator checks.
        at = @At(value = "FIELD", target = "Lnet/minecraft/world/entity/player/Player;experienceLevel:I", ordinal = 0),
        cancellable = true
    )
    private void noLostExperience$replacePlayerDrop(CallbackInfoReturnable<Integer> reward) {
        Player player = (Player) (Object) this;
        reward.setReturnValue(Experience.total(player.experienceLevel, player.experienceProgress, player.getXpNeededForNextLevel()));
    }
}
