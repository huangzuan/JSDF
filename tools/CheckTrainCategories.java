import dev.ropeplatform.client.TrainCategory;

public class CheckTrainCategories {
    public static void main(String[] args) {
        check("kintetsu_8a", "近鉄8A系", "", "8A系");
        check("kintetsu_1435", "近铁1435系 VW35", "", "1435系");
        check("jr_e235", "JR East E235-1000", "", "E235-1000");
        check("jr_e235", "E235系0番台", "", "E235系");
        check("lu_1996", "London Underground 1996 Stock", "", "1996 Stock");
        check("br_101", "BR 101", "", "BR101");
        check("renfe_447", "RENFE 447", "", "447");
        check("m_train", "M-Train Original", "", "M-TRAIN");
        check("sample_cab_1", "Custom Train", "demo_metro", "demo metro");
        System.out.println("PASS: Japanese, alphanumeric, international and family classifications");
    }

    private static void check(String id, String name, String family, String expected) {
        String actual = TrainCategory.identify(id, name, family);
        if (!actual.equals(expected)) throw new AssertionError(name + " -> " + actual);
    }
}
