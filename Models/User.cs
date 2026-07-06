namespace Reffin.Models
{
    public class User
    {
        public static User of(UserRequest request)
        {
            return new User(request.username, request.password);
        }

        public Guid UserId { get; set; }
        public string Username { get; } = string.Empty;
        public string HashedPassword { get; } = string.Empty;

        public User(string username, string hashedPassword)
        {
            UserId = Guid.NewGuid();
            Username = username;
            HashedPassword = hashedPassword;
        }
    }

    public class UserEntity
    {
        public UserEntity(string userName, string hashedPassword)
            : this(Guid.NewGuid(), userName, hashedPassword)
        {
        }

        private UserEntity(Guid userId, string username, string hashedPassword)
        {
            UserId = userId;
            Username = username;
            HashedPassword = hashedPassword;
            CreatedAt = DateTime.UtcNow;
        }

        public static UserEntity of(User user)
        {
            return new UserEntity(user.UserId, user.Username, user.HashedPassword);
        }

        public static UserEntity of(UserRequest user)
        {
            return new UserEntity(user.username, user.password);//TODO: hash
        }

        public Guid UserId { get; set; }
        public string Username { get; set; } = string.Empty;
        public string HashedPassword { get; set; } = string.Empty;
        public DateTime CreatedAt { get; set; }
    }

    public record UserRequest(string username, string password);
}
