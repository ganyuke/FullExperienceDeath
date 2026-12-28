package org.nextcolor.nolostexperience.forge;

import java.lang.reflect.Field;
import java.lang.reflect.Method;

final class ForgeCompat {
    private static final String[] SERVER_PLAYER_CLASSES = {
        "net.minecraft.server.level.ServerPlayer",
        "net.minecraft.entity.player.ServerPlayerEntity",
        "net.minecraft.entity.player.EntityPlayerMP"
    };
    private static final String[] DROP_EVENT_ENTITY_METHODS = {"getEntityLiving", "getEntity"};
    private static final String[] SPECTATOR_METHODS = {"isSpectator", "func_175149_v", "m_5833_"};
    private static final String[] WORLD_METHODS = {
        "level", "getCommandSenderWorld", "getEntityWorld", "getLevel",
        "func_130014_f_", "m_9236_", "m_20193_"
    };
    private static final String[] GAME_RULES_METHODS = {"getGameRules", "func_82736_K", "m_46469_"};
    private static final String[] STRING_RULE_METHODS = {"getBoolean", "getGameRuleBooleanValue", "func_82766_b"};
    private static final String[] KEEP_INVENTORY_FIELDS = {
        "RULE_KEEPINVENTORY", "KEEP_INVENTORY", "field_223600_c", "f_46133_"
    };
    private static final String[] KEYED_RULE_METHODS = {"getBoolean", "func_223586_b", "m_46207_"};
    private static final String[] EXPERIENCE_LEVEL_FIELDS = {"experienceLevel", "field_71068_ca", "f_36078_"};
    private static final String[] EXPERIENCE_PROGRESS_FIELDS = {
        "experienceProgress", "experience", "field_71106_cc", "f_36080_"
    };
    private static final String[] NEXT_LEVEL_METHODS = {
        "getXpNeededForNextLevel", "xpBarCap", "func_71050_bK", "m_36323_"
    };

    private final Class<?> serverPlayerType;
    private final Method dropEventEntity;
    private final Field dropEventEntityField;
    private final Method spectator;
    private final Method world;
    private final Method gameRules;
    private final Method readGameRule;
    private final Object keepInventoryKey;
    private final Field experienceLevel;
    private final Field experienceProgress;
    private final Method pointsToNextLevel;

    ForgeCompat(Class<?> dropEventType) {
        try {
            serverPlayerType = findClass(dropEventType.getClassLoader(), SERVER_PLAYER_CLASSES);
            dropEventEntity = findOptionalMethod(dropEventType, DROP_EVENT_ENTITY_METHODS);
            dropEventEntityField = dropEventEntity == null ? dropEventType.getField("entityLiving") : null;
            spectator = findMethod(serverPlayerType, SPECTATOR_METHODS);
            world = findMethod(serverPlayerType, WORLD_METHODS);
            gameRules = findMethod(world.getReturnType(), GAME_RULES_METHODS);

            Class<?> gameRulesType = gameRules.getReturnType();
            Method stringRule = findOptionalMethod(gameRulesType, new Class<?>[] {String.class}, STRING_RULE_METHODS);
            if (stringRule == null) {
                Field keepInventoryField = findField(gameRulesType, KEEP_INVENTORY_FIELDS);
                keepInventoryKey = keepInventoryField.get(null);
                readGameRule = findMethod(gameRulesType, new Class<?>[] {keepInventoryField.getType()}, KEYED_RULE_METHODS);
            } else {
                keepInventoryKey = "keepInventory";
                readGameRule = stringRule;
            }

            experienceLevel = findField(serverPlayerType, EXPERIENCE_LEVEL_FIELDS);
            experienceProgress = findField(serverPlayerType, EXPERIENCE_PROGRESS_FIELDS);
            pointsToNextLevel = findMethod(serverPlayerType, NEXT_LEVEL_METHODS);
        } catch (ReflectiveOperationException exception) {
            throw new IllegalStateException("Could not find the Forge player death methods", exception);
        }
    }

    Object player(Object dropEvent) {
        try {
            if (dropEventEntity != null) {
                return dropEventEntity.invoke(dropEvent);
            }
            return dropEventEntityField.get(dropEvent);
        } catch (ReflectiveOperationException exception) {
            throw new IllegalStateException("Could not read the dying entity", exception);
        }
    }

    boolean isPlayer(Object entity) {
        return serverPlayerType.isInstance(entity);
    }

    boolean isSpectator(Object player) {
        return invokeBoolean(spectator, player);
    }

    boolean keepsInventory(Object player) {
        try {
            Object rules = gameRules.invoke(world.invoke(player));
            return (boolean) readGameRule.invoke(rules, keepInventoryKey);
        } catch (ReflectiveOperationException exception) {
            throw new IllegalStateException("Could not read keepInventory", exception);
        }
    }

    int level(Object player) {
        try {
            return experienceLevel.getInt(player);
        } catch (IllegalAccessException exception) {
            throw new IllegalStateException("Could not read the experience level", exception);
        }
    }

    float progress(Object player) {
        try {
            return experienceProgress.getFloat(player);
        } catch (IllegalAccessException exception) {
            throw new IllegalStateException("Could not read the experience progress", exception);
        }
    }

    int pointsToNextLevel(Object player) {
        try {
            return (int) pointsToNextLevel.invoke(player);
        } catch (ReflectiveOperationException exception) {
            throw new IllegalStateException("Could not read the next experience level cost", exception);
        }
    }

    private static boolean invokeBoolean(Method method, Object target) {
        try {
            return (boolean) method.invoke(target);
        } catch (ReflectiveOperationException exception) {
            throw new IllegalStateException("Could not call " + method.getName(), exception);
        }
    }

    private static Class<?> findClass(ClassLoader loader, String[] names) throws ClassNotFoundException {
        for (String name : names) {
            try {
                return Class.forName(name, false, loader);
            } catch (ClassNotFoundException ignored) {
            }
        }
        throw new ClassNotFoundException(String.join(", ", names));
    }

    private static Field findField(Class<?> type, String[] names) throws NoSuchFieldException {
        for (String name : names) {
            try {
                return type.getField(name);
            } catch (NoSuchFieldException ignored) {
            }
        }
        throw new NoSuchFieldException(type.getName() + ": " + String.join(", ", names));
    }

    private static Method findMethod(Class<?> type, String[] names) throws NoSuchMethodException {
        return findMethod(type, new Class<?>[0], names);
    }

    private static Method findMethod(Class<?> type, Class<?>[] parameters, String[] names)
            throws NoSuchMethodException {
        Method method = findOptionalMethod(type, parameters, names);
        if (method == null) {
            throw new NoSuchMethodException(type.getName() + ": " + String.join(", ", names));
        }
        return method;
    }

    private static Method findOptionalMethod(Class<?> type, String[] names) {
        return findOptionalMethod(type, new Class<?>[0], names);
    }

    private static Method findOptionalMethod(Class<?> type, Class<?>[] parameters, String[] names) {
        for (String name : names) {
            try {
                return type.getMethod(name, parameters);
            } catch (NoSuchMethodException ignored) {
            }
        }
        return null;
    }
}
