package dev.ropeplatform.client;

import java.util.Locale;
import java.util.regex.Pattern;

/** Recognise Japanese series, international model numbers and existing family tags. */
public final class TrainCategory {
    private static final Pattern SERIES = Pattern.compile(
            "((?:[A-Z]{0,3}\\d{2,5}|\\d{1,3}[A-Z])(?:[-－]\\d{1,4})?)\\s*(?:系|型|series)", Pattern.CASE_INSENSITIVE);
    private static final Pattern STOCK = Pattern.compile("\\b([A-Z]?\\d{2,4}|[A-Z])[- ]*stock\\b", Pattern.CASE_INSENSITIVE);
    private static final Pattern LETTER_NUMBER = Pattern.compile("\\b([A-Z]{1,3}[- ]?\\d{2,5}(?:-\\d{1,4})?)\\b", Pattern.CASE_INSENSITIVE);
    private static final Pattern NUMBER = Pattern.compile("\\b(\\d{2,5}(?:-\\d{1,4})?)\\b");
    private static final Pattern ID_NUMBER = Pattern.compile("(?:^|[_:])((?:e|n|h|sp|br)?\\d{2,5})(?:[_:]|$)", Pattern.CASE_INSENSITIVE);
    private static final Pattern NAMED_TRAIN = Pattern.compile("\\b([A-Z][- ]?train)\\b", Pattern.CASE_INSENSITIVE);

    private TrainCategory() {}

    public static String identify(String id, String name, String family) {
        var matcher = SERIES.matcher(name);
        if (matcher.find()) return matcher.group(1).toUpperCase(Locale.ROOT) + "系";
        matcher = STOCK.matcher(name);
        if (matcher.find()) return matcher.group(1).toUpperCase(Locale.ROOT) + " Stock";
        matcher = LETTER_NUMBER.matcher(name);
        if (matcher.find()) return matcher.group(1).replace(" ", "").toUpperCase(Locale.ROOT);
        matcher = NAMED_TRAIN.matcher(name);
        if (matcher.find()) return matcher.group(1).toUpperCase(Locale.ROOT);
        matcher = NUMBER.matcher(name);
        if (matcher.find()) return matcher.group(1);
        matcher = ID_NUMBER.matcher(family.isBlank() ? id : family);
        if (matcher.find()) return matcher.group(1).toUpperCase(Locale.ROOT);
        if (!family.isBlank()) return family.replace('_', ' ').replace(':', ' ').strip();
        // Resource IDs remain a useful category when no series/family is supplied.
        String root = id.replaceFirst("(?i)_(?:cab|trailer|motor|link)(?:_.*)?$", "");
        return root.replace('_', ' ').replace(':', ' ').strip();
    }
}
