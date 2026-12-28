package org.nextcolor.nolostexperience.mixin;

import org.nextcolor.nolostexperience.Experience;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.gamerules.GameRules;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

@Mixin(LivingEntity.class)
abstract class LivingEntityMixin {
    @ModifyArg(
        method = "dropExperience",
        at = @At(
            value = "INVOKE",
            target = "Lnet/minecraft/world/entity/ExperienceOrb;award(Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/world/phys/Vec3;I)V"
        ),
        index = 2
    )
    private int noLostExperience$replacePlayerDrop(int vanillaExperience) {
        if (!((Object) this instanceof ServerPlayer player)
                || player.isSpectator()
                || player.level().getGameRules().get(GameRules.KEEP_INVENTORY)) {
            return vanillaExperience;
        }

        return Experience.total(player.experienceLevel, player.experienceProgress, player.getXpNeededForNextLevel());
    }
}
