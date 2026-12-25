package dev.nolostexperience.mixin;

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

        long level = player.experienceLevel;
        // Sum the XP costs of all completed levels, then add the current bar.
        long points;
        if (level <= 16) {
            points = level * (level + 6);
        } else if (level <= 31) {
            points = (level * (5 * level - 81) + 720) / 2;
        } else {
            points = (level * (9 * level - 325) + 4440) / 2;
        }
        points += Math.round(player.experienceProgress * player.getXpNeededForNextLevel());
        return (int) Math.min(points, Integer.MAX_VALUE);
    }
}
