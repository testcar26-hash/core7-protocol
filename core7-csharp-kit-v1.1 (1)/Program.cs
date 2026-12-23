using System;
using System.Collections.Generic;
using Core7;

class Program
{
    static void Main()
    {
        var rt = new Core7CSharpRuntime(
            extTools: new Dictionary<string, Func<double, double>>
            {
                { "ApplyRageCombo", baseDmg => baseDmg * 1.8 },
                { "CalcManaShield", mana => Math.Round(mana * 0.4) }
            }
        );

        // Загружаем статы персонажа из игры в формате JSON
        rt.LoadStateFromJson("{\"hp\":120,\"mana\":50,\"stamina\":60,\"aggro\":10,\"base_dmg\":30}");

        string script = @"
#1-10:
&1: hp = hp - 50
&1: stamina = stamina - 45
&1: aggro = aggro + 80
~3d
>5: &2: rage_dmg = @ext.ApplyRageCombo(base_dmg)
&2: stamina = stamina - 15
<1: &3: shield = @ext.CalcManaShield(mana)
&3: hp = hp + shield
^23m
&1: net_power = rage_dmg + shield - aggro
#1,2,3,4,5,6,7,8,9,10
";
        rt.Run(script);
        Console.WriteLine("JSON_EXPORT: " + rt.ExportStateToJson());
    }
}
