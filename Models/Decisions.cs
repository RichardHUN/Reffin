using System.ComponentModel;

namespace Reffin.Models
{
    public enum Decisions
    {
        Goal,
        Penalty,
        [Description("Yellow Card")]
        Yellowcard,
        [Description("Second Yellow Card")]
        Secondyellowcard,
        [Description("Red Card")]
        Redcard,
        Advantage,
        Offside,
        [Description("Free Kick")]
        Freekick,
        [Description("Hand Ball")]
        Handball,
        [Description("Corner Kick")]
        Cornerkick,
        [Description("Goal Kick")]
        Goalkick,
        [Description("Throw In")]
        Throwin,
        [Description("Drop Ball")]
        Dropball,
        [Description("Injury Stoppage")]
        Injurystoppage,
        [Description("Unsporting Conduct")]
        Unsportingconduct,
        Dissent
    }
}
